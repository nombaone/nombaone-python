"""Subscriptions — the core billing object, plus schedule and dunning."""

from __future__ import annotations

from typing import Optional, Union

from .._models import NOT_GIVEN, Kobo, Metadata, Mode, NombaModel, NotGiven, RequestOptions
from .._pagination import AsyncPage, SyncPage
from .._utils import seg
from ._base import AsyncAPIResource, SyncAPIResource
from ._shared import Discount, DomainEvent, InvoiceLineItem
from .payment_methods import PaymentMethod

__all__ = [
    "Subscription",
    "SubscriptionItem",
    "UpcomingInvoice",
    "SubscriptionScheduleObject",
    "SchedulePhase",
    "DunningState",
    "DunningAttempt",
    "Subscriptions",
    "AsyncSubscriptions",
    "SubscriptionSchedules",
    "AsyncSubscriptionSchedules",
    "SubscriptionDunning",
    "AsyncSubscriptionDunning",
]


class SubscriptionItem(NombaModel):
    """One priced line in a subscription."""

    id: str
    price_id: str
    quantity: int


class Subscription(NombaModel):
    """One customer's recurring relationship with one price.

    The engine bills it every cycle, retries failures through dunning, and reports
    every transition as a webhook event. Involuntary churn is
    ``status == "canceled"`` with ``cancellation_reason == "involuntary"`` — there
    is no separate ``churned`` status.
    """

    #: Always ``"subscription"``.
    domain: str
    #: ``nbo…sub``
    id: str
    customer_id: str
    price_id: str
    #: ``incomplete`` | ``incomplete_expired`` | ``trialing`` | ``active`` |
    #: ``past_due`` | ``paused`` | ``canceled``.
    status: str
    #: ``charge_automatically`` | ``send_invoice``.
    collection_method: str
    current_period_index: int
    current_period_start: Optional[str] = None
    current_period_end: Optional[str] = None
    trial_start: Optional[str] = None
    trial_end: Optional[str] = None
    cancel_at_period_end: bool
    canceled_at: Optional[str] = None
    ended_at: Optional[str] = None
    #: ``voluntary`` | ``involuntary`` | ``None``.
    cancellation_reason: Optional[str] = None
    default_payment_method_id: Optional[str] = None
    items: list[SubscriptionItem] = []
    latest_invoice_id: Optional[str] = None
    #: Always ``"NGN"``.
    currency: str
    mode: Mode
    created_at: str


class UpcomingInvoice(NombaModel):
    """A preview of the next cycle's invoice — nothing is charged or stored."""

    #: Always ``"upcoming_invoice"``.
    domain: str
    subscription_id: str
    period_index: int
    period_start: str
    period_end: str
    #: ``subscription_create`` | ``subscription_cycle`` | ``subscription_update`` | ``manual``.
    billing_reason: str
    subtotal_in_kobo: Kobo
    total_in_kobo: Kobo
    amount_due_in_kobo: Kobo
    currency: str
    line_items: list[InvoiceLineItem] = []
    mode: Mode


class SchedulePhase(NombaModel):
    """One phase of a subscription schedule."""

    start_index: int
    price_id: str
    quantity: Optional[int] = None
    consumed_at: Optional[str] = None


class SubscriptionScheduleObject(NombaModel):
    """A queued change that applies at a period boundary instead of mid-cycle."""

    #: Always ``"subscription_schedule"``.
    domain: str
    #: ``nbo…sch``
    id: str
    subscription_id: str
    #: ``active`` | ``released`` | ``canceled``.
    status: str
    phases: list[SchedulePhase] = []
    mode: Mode
    created_at: str
    updated_at: str


class DunningAttempt(NombaModel):
    """One retry in a recovery run."""

    #: Always ``"dunning_attempt"``.
    domain: str
    #: ``nbo…dun``
    id: str
    attempt_number: int
    #: ``scheduled`` | ``attempting`` | ``succeeded`` | ``rescheduled`` |
    #: ``card_update_required`` | ``exhausted``.
    status: str
    #: ``reschedule`` | ``card_update_required`` | ``short_path``.
    branch: str
    rail_key: Optional[str] = None
    failure_reason: Optional[str] = None
    gateway_message: Optional[str] = None
    outcome: Optional[str] = None
    scheduled_at: str
    executed_at: Optional[str] = None
    next_attempt_at: Optional[str] = None
    created_at: str


class DunningState(NombaModel):
    """Where a subscription stands in recovery.

    ``past_due`` is **not** canceled — read ``grace_access_until`` before cutting a
    subscriber off.
    """

    #: Always ``"dunning_state"``.
    domain: str
    subscription_ref: str
    invoice_ref: Optional[str] = None
    #: Attempt status, or ``"none"``.
    status: str
    attempts_used: int
    max_attempts: int
    next_attempt_at: Optional[str] = None
    grace_access_until: Optional[str] = None
    attempts: list[DunningAttempt] = []


# --------------------------------------------------------------------------- #
# Nested: schedule
# --------------------------------------------------------------------------- #


class SubscriptionSchedules(SyncAPIResource):
    """Scheduled (next-cycle) changes queued against a subscription (``…/schedule``)."""

    def create(
        self,
        subscription_id: str,
        *,
        price_id: str,
        quantity: Union[int, NotGiven] = NOT_GIVEN,
        effective_at: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> SubscriptionScheduleObject:
        """Queue a change for the next cycle boundary.

        The safe way to switch billing intervals (mid-cycle interval proration is
        unsupported).

        Raises:
            ConflictError: 409 ``SUBSCRIPTION_SCHEDULE_CONFLICT``.
        """
        return self._client._request(
            "post",
            f"/subscriptions/{seg(subscription_id)}/schedule",
            cast_to=SubscriptionScheduleObject,
            body={"priceId": price_id, "quantity": quantity, "effectiveAt": effective_at},
            options=options,
        )

    def retrieve(
        self, subscription_id: str, *, options: Optional[RequestOptions] = None
    ) -> SubscriptionScheduleObject:
        """Retrieve the subscription's schedule.

        Raises:
            NotFoundError: 404 ``SUBSCRIPTION_SCHEDULE_NOT_FOUND``.
        """
        return self._client._request(
            "get",
            f"/subscriptions/{seg(subscription_id)}/schedule",
            cast_to=SubscriptionScheduleObject,
            options=options,
        )

    def release(
        self, subscription_id: str, *, options: Optional[RequestOptions] = None
    ) -> SubscriptionScheduleObject:
        """Cancel the pending schedule before it applies."""
        return self._client._request(
            "delete",
            f"/subscriptions/{seg(subscription_id)}/schedule",
            cast_to=SubscriptionScheduleObject,
            options=options,
        )


class AsyncSubscriptionSchedules(AsyncAPIResource):
    """Scheduled (next-cycle) changes (async)."""

    async def create(
        self,
        subscription_id: str,
        *,
        price_id: str,
        quantity: Union[int, NotGiven] = NOT_GIVEN,
        effective_at: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> SubscriptionScheduleObject:
        """Queue a change for the next cycle boundary. See :meth:`SubscriptionSchedules.create`."""
        return await self._client._request(
            "post",
            f"/subscriptions/{seg(subscription_id)}/schedule",
            cast_to=SubscriptionScheduleObject,
            body={"priceId": price_id, "quantity": quantity, "effectiveAt": effective_at},
            options=options,
        )

    async def retrieve(
        self, subscription_id: str, *, options: Optional[RequestOptions] = None
    ) -> SubscriptionScheduleObject:
        """Retrieve the subscription's schedule. See :meth:`SubscriptionSchedules.retrieve`."""
        return await self._client._request(
            "get",
            f"/subscriptions/{seg(subscription_id)}/schedule",
            cast_to=SubscriptionScheduleObject,
            options=options,
        )

    async def release(
        self, subscription_id: str, *, options: Optional[RequestOptions] = None
    ) -> SubscriptionScheduleObject:
        """Cancel the pending schedule. See :meth:`SubscriptionSchedules.release`."""
        return await self._client._request(
            "delete",
            f"/subscriptions/{seg(subscription_id)}/schedule",
            cast_to=SubscriptionScheduleObject,
            options=options,
        )


# --------------------------------------------------------------------------- #
# Nested: dunning
# --------------------------------------------------------------------------- #


class SubscriptionDunning(SyncAPIResource):
    """Read-only view into a subscription's recovery state (``…/dunning``)."""

    def retrieve(
        self, subscription_id: str, *, options: Optional[RequestOptions] = None
    ) -> DunningState:
        """Where the subscription stands in dunning.

        Check ``grace_access_until`` before cutting access — ``past_due`` usually
        means "not yet", not "no".
        """
        return self._client._request(
            "get",
            f"/subscriptions/{seg(subscription_id)}/dunning",
            cast_to=DunningState,
            options=options,
        )

    def list_attempts(
        self,
        subscription_id: str,
        *,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        cursor: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> SyncPage[DunningAttempt]:
        """List every recovery attempt, newest first."""
        return self._client._request_page(
            "get",
            f"/subscriptions/{seg(subscription_id)}/dunning/attempts",
            item_cast=DunningAttempt,
            query={"limit": limit, "cursor": cursor},
            options=options,
        )


class AsyncSubscriptionDunning(AsyncAPIResource):
    """Read-only view into a subscription's recovery state (async)."""

    async def retrieve(
        self, subscription_id: str, *, options: Optional[RequestOptions] = None
    ) -> DunningState:
        """Where the subscription stands in dunning. See :meth:`SubscriptionDunning.retrieve`."""
        return await self._client._request(
            "get",
            f"/subscriptions/{seg(subscription_id)}/dunning",
            cast_to=DunningState,
            options=options,
        )

    async def list_attempts(
        self,
        subscription_id: str,
        *,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        cursor: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> AsyncPage[DunningAttempt]:
        """List every recovery attempt, newest first. See :meth:`SubscriptionDunning.list_attempts`."""
        return await self._client._request_page(
            "get",
            f"/subscriptions/{seg(subscription_id)}/dunning/attempts",
            item_cast=DunningAttempt,
            query={"limit": limit, "cursor": cursor},
            options=options,
        )


# --------------------------------------------------------------------------- #
# Subscriptions
# --------------------------------------------------------------------------- #


class Subscriptions(SyncAPIResource):
    """Subscriptions — the core object.

    Create one against a customer and a price; the engine handles cycles,
    invoices, retries, and recovery.

    ::

        subscription = nombaone.subscriptions.create(
            customer_id=customer.id, price_id=price.id, payment_method_id=method.id,
        )
        print(subscription.status)  # "active"
    """

    def __init__(self, client) -> None:  # type: ignore[no-untyped-def]
        super().__init__(client)
        #: Scheduled (next-cycle) changes.
        self.schedule = SubscriptionSchedules(client)
        #: Recovery/dunning state (read-only).
        self.dunning = SubscriptionDunning(client)

    def create(
        self,
        *,
        customer_id: str,
        price_id: str,
        payment_method_id: Union[str, NotGiven] = NOT_GIVEN,
        collection_method: Union[str, NotGiven] = NOT_GIVEN,
        trial_days: Union[int, NotGiven] = NOT_GIVEN,
        quantity: Union[int, NotGiven] = NOT_GIVEN,
        metadata: Union[Metadata, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Subscription:
        """Create a subscription.

        This can move money (the first charge), so the SDK sends an
        ``Idempotency-Key`` automatically and reuses it across its own retries.

        Args:
            customer_id: ``nbo…cus``.
            price_id: ``nbo…prc`` — subscriptions reference a price, not a plan.
            payment_method_id: Required for ``charge_automatically`` unless
                ``trial_days > 0`` (the first charge is deferred to trial end).
            collection_method: ``charge_automatically`` (default) | ``send_invoice``.

        Raises:
            ValidationError: 422 — e.g. a missing payment method without a trial.
            ConflictError: 409 ``SUBSCRIPTION_PAYMENT_METHOD_REQUIRED``.
        """
        return self._client._request(
            "post",
            "/subscriptions",
            cast_to=Subscription,
            body={
                "customerId": customer_id,
                "priceId": price_id,
                "paymentMethodId": payment_method_id,
                "collectionMethod": collection_method,
                "trialDays": trial_days,
                "quantity": quantity,
                "metadata": metadata,
            },
            options=options,
        )

    def retrieve(
        self, subscription_id: str, *, options: Optional[RequestOptions] = None
    ) -> Subscription:
        """Retrieve a subscription by id.

        Raises:
            NotFoundError: 404 ``SUBSCRIPTION_NOT_FOUND``.
        """
        return self._client._request(
            "get", f"/subscriptions/{seg(subscription_id)}", cast_to=Subscription, options=options
        )

    def update(
        self,
        subscription_id: str,
        *,
        default_payment_method_id: Union[str, NotGiven] = NOT_GIVEN,
        metadata: Union[Metadata, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Subscription:
        """Edit metadata or the default payment method.

        For price/quantity/interval changes use :meth:`change` — those prorate.
        At least one field is required.
        """
        return self._client._request(
            "patch",
            f"/subscriptions/{seg(subscription_id)}",
            cast_to=Subscription,
            body={"defaultPaymentMethodId": default_payment_method_id, "metadata": metadata},
            options=options,
        )

    def list(
        self,
        *,
        customer_id: Union[str, NotGiven] = NOT_GIVEN,
        status: Union[str, NotGiven] = NOT_GIVEN,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        cursor: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> SyncPage[Subscription]:
        """List subscriptions, newest first."""
        return self._client._request_page(
            "get",
            "/subscriptions",
            item_cast=Subscription,
            query={"customerId": customer_id, "status": status, "limit": limit, "cursor": cursor},
            options=options,
        )

    def list_events(
        self,
        subscription_id: str,
        *,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        cursor: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> SyncPage[DomainEvent]:
        """The subscription's audit trail of domain events, newest first."""
        return self._client._request_page(
            "get",
            f"/subscriptions/{seg(subscription_id)}/events",
            item_cast=DomainEvent,
            query={"limit": limit, "cursor": cursor},
            options=options,
        )

    def pause(
        self,
        subscription_id: str,
        *,
        max_days: Union[int, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Subscription:
        """Pause billing. The subscription keeps its place in the cycle and resumes cleanly.

        Raises:
            ConflictError: 409 ``SUBSCRIPTION_ILLEGAL_TRANSITION``.
        """
        return self._client._request(
            "post",
            f"/subscriptions/{seg(subscription_id)}/pause",
            cast_to=Subscription,
            body={"maxDays": max_days},
            options=options,
        )

    def resume(
        self, subscription_id: str, *, options: Optional[RequestOptions] = None
    ) -> Subscription:
        """Resume a paused subscription."""
        return self._client._request(
            "post",
            f"/subscriptions/{seg(subscription_id)}/resume",
            cast_to=Subscription,
            body={},
            options=options,
        )

    def cancel(
        self,
        subscription_id: str,
        *,
        mode: Union[str, NotGiven] = NOT_GIVEN,
        comment: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Subscription:
        """Cancel a subscription — immediately (default) or at period end.

        Args:
            mode: ``now`` (default) | ``at_period_end`` (keeps access until the cycle closes).

        Example::

            nombaone.subscriptions.cancel(subscription.id, mode="at_period_end")
        """
        return self._client._request(
            "post",
            f"/subscriptions/{seg(subscription_id)}/cancel",
            cast_to=Subscription,
            body={"mode": mode, "comment": comment},
            options=options,
        )

    def resubscribe(
        self,
        subscription_id: str,
        *,
        price_id: Union[str, NotGiven] = NOT_GIVEN,
        payment_method_id: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Subscription:
        """Start a fresh subscription for a canceled one's customer.

        Reuses the old price / payment method unless overridden. The subscription
        must be in a terminal state.

        Raises:
            ConflictError: 409 ``SUBSCRIPTION_NOT_TERMINAL``.
        """
        return self._client._request(
            "post",
            f"/subscriptions/{seg(subscription_id)}/resubscribe",
            cast_to=Subscription,
            body={"priceId": price_id, "paymentMethodId": payment_method_id},
            options=options,
        )

    def change(
        self,
        subscription_id: str,
        *,
        price_id: Union[str, NotGiven] = NOT_GIVEN,
        quantity: Union[int, NotGiven] = NOT_GIVEN,
        interval_switch: Union[bool, NotGiven] = NOT_GIVEN,
        proration_behavior: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Subscription:
        """Change price or quantity mid-cycle, prorating by default.

        Switching the billing interval mid-cycle is unsupported
        (``PRORATION_INTERVAL_SWITCH_UNSUPPORTED``) — queue it with
        :meth:`SubscriptionSchedules.create` instead. At least one of ``price_id``,
        ``quantity``, or ``interval_switch`` is required.

        Args:
            proration_behavior: ``create_prorations`` (default) | ``none``.

        Example::

            nombaone.subscriptions.change(subscription.id, price_id=bigger_price.id)
        """
        return self._client._request(
            "post",
            f"/subscriptions/{seg(subscription_id)}/change",
            cast_to=Subscription,
            body={
                "priceId": price_id,
                "quantity": quantity,
                "intervalSwitch": interval_switch,
                "prorationBehavior": proration_behavior,
            },
            options=options,
        )

    def update_payment_method(
        self,
        subscription_id: str,
        *,
        payment_method_reference: Union[str, NotGiven] = NOT_GIVEN,
        checkout_token: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> PaymentMethod:
        """Swap the payment method that bills this subscription — the card-update path
        during dunning.

        Pass exactly one of ``payment_method_reference`` or ``checkout_token``.
        Returns the newly-attached :class:`~nombaone.PaymentMethod`. (The OpenAPI spec
        declares a ``Subscription`` here, but the deployed API returns the payment
        method — the SDK follows the runtime.)
        """
        return self._client._request(
            "post",
            f"/subscriptions/{seg(subscription_id)}/payment-method",
            cast_to=PaymentMethod,
            body={
                "paymentMethodReference": payment_method_reference,
                "checkoutToken": checkout_token,
            },
            options=options,
        )

    def retrieve_upcoming_invoice(
        self, subscription_id: str, *, options: Optional[RequestOptions] = None
    ) -> UpcomingInvoice:
        """Preview the next invoice without charging or storing anything."""
        return self._client._request(
            "get",
            f"/subscriptions/{seg(subscription_id)}/upcoming-invoice",
            cast_to=UpcomingInvoice,
            options=options,
        )

    def apply_discount(
        self, subscription_id: str, *, coupon: str, options: Optional[RequestOptions] = None
    ) -> Discount:
        """Apply a coupon to this subscription only.

        Args:
            coupon: A coupon id (``nbo…cpn``) or its code.
        """
        return self._client._request(
            "post",
            f"/subscriptions/{seg(subscription_id)}/discount",
            cast_to=Discount,
            body={"coupon": coupon},
            options=options,
        )

    def remove_discount(
        self, subscription_id: str, *, options: Optional[RequestOptions] = None
    ) -> Discount:
        """Remove the subscription's active discount. Returns the ended discount."""
        return self._client._request(
            "delete",
            f"/subscriptions/{seg(subscription_id)}/discount",
            cast_to=Discount,
            options=options,
        )


class AsyncSubscriptions(AsyncAPIResource):
    """Subscriptions — the core object (async).

    ::

        subscription = await nombaone.subscriptions.create(
            customer_id=customer.id, price_id=price.id, payment_method_id=method.id,
        )
    """

    def __init__(self, client) -> None:  # type: ignore[no-untyped-def]
        super().__init__(client)
        #: Scheduled (next-cycle) changes.
        self.schedule = AsyncSubscriptionSchedules(client)
        #: Recovery/dunning state (read-only).
        self.dunning = AsyncSubscriptionDunning(client)

    async def create(
        self,
        *,
        customer_id: str,
        price_id: str,
        payment_method_id: Union[str, NotGiven] = NOT_GIVEN,
        collection_method: Union[str, NotGiven] = NOT_GIVEN,
        trial_days: Union[int, NotGiven] = NOT_GIVEN,
        quantity: Union[int, NotGiven] = NOT_GIVEN,
        metadata: Union[Metadata, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Subscription:
        """Create a subscription. See :meth:`Subscriptions.create`."""
        return await self._client._request(
            "post",
            "/subscriptions",
            cast_to=Subscription,
            body={
                "customerId": customer_id,
                "priceId": price_id,
                "paymentMethodId": payment_method_id,
                "collectionMethod": collection_method,
                "trialDays": trial_days,
                "quantity": quantity,
                "metadata": metadata,
            },
            options=options,
        )

    async def retrieve(
        self, subscription_id: str, *, options: Optional[RequestOptions] = None
    ) -> Subscription:
        """Retrieve a subscription by id. See :meth:`Subscriptions.retrieve`."""
        return await self._client._request(
            "get", f"/subscriptions/{seg(subscription_id)}", cast_to=Subscription, options=options
        )

    async def update(
        self,
        subscription_id: str,
        *,
        default_payment_method_id: Union[str, NotGiven] = NOT_GIVEN,
        metadata: Union[Metadata, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Subscription:
        """Edit metadata or the default payment method. See :meth:`Subscriptions.update`."""
        return await self._client._request(
            "patch",
            f"/subscriptions/{seg(subscription_id)}",
            cast_to=Subscription,
            body={"defaultPaymentMethodId": default_payment_method_id, "metadata": metadata},
            options=options,
        )

    async def list(
        self,
        *,
        customer_id: Union[str, NotGiven] = NOT_GIVEN,
        status: Union[str, NotGiven] = NOT_GIVEN,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        cursor: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> AsyncPage[Subscription]:
        """List subscriptions, newest first. See :meth:`Subscriptions.list`."""
        return await self._client._request_page(
            "get",
            "/subscriptions",
            item_cast=Subscription,
            query={"customerId": customer_id, "status": status, "limit": limit, "cursor": cursor},
            options=options,
        )

    async def list_events(
        self,
        subscription_id: str,
        *,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        cursor: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> AsyncPage[DomainEvent]:
        """The subscription's domain-event audit trail. See :meth:`Subscriptions.list_events`."""
        return await self._client._request_page(
            "get",
            f"/subscriptions/{seg(subscription_id)}/events",
            item_cast=DomainEvent,
            query={"limit": limit, "cursor": cursor},
            options=options,
        )

    async def pause(
        self,
        subscription_id: str,
        *,
        max_days: Union[int, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Subscription:
        """Pause billing. See :meth:`Subscriptions.pause`."""
        return await self._client._request(
            "post",
            f"/subscriptions/{seg(subscription_id)}/pause",
            cast_to=Subscription,
            body={"maxDays": max_days},
            options=options,
        )

    async def resume(
        self, subscription_id: str, *, options: Optional[RequestOptions] = None
    ) -> Subscription:
        """Resume a paused subscription. See :meth:`Subscriptions.resume`."""
        return await self._client._request(
            "post",
            f"/subscriptions/{seg(subscription_id)}/resume",
            cast_to=Subscription,
            body={},
            options=options,
        )

    async def cancel(
        self,
        subscription_id: str,
        *,
        mode: Union[str, NotGiven] = NOT_GIVEN,
        comment: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Subscription:
        """Cancel a subscription. See :meth:`Subscriptions.cancel`."""
        return await self._client._request(
            "post",
            f"/subscriptions/{seg(subscription_id)}/cancel",
            cast_to=Subscription,
            body={"mode": mode, "comment": comment},
            options=options,
        )

    async def resubscribe(
        self,
        subscription_id: str,
        *,
        price_id: Union[str, NotGiven] = NOT_GIVEN,
        payment_method_id: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Subscription:
        """Start a fresh subscription for a canceled one's customer. See :meth:`Subscriptions.resubscribe`."""
        return await self._client._request(
            "post",
            f"/subscriptions/{seg(subscription_id)}/resubscribe",
            cast_to=Subscription,
            body={"priceId": price_id, "paymentMethodId": payment_method_id},
            options=options,
        )

    async def change(
        self,
        subscription_id: str,
        *,
        price_id: Union[str, NotGiven] = NOT_GIVEN,
        quantity: Union[int, NotGiven] = NOT_GIVEN,
        interval_switch: Union[bool, NotGiven] = NOT_GIVEN,
        proration_behavior: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Subscription:
        """Change price or quantity mid-cycle, prorating by default. See :meth:`Subscriptions.change`."""
        return await self._client._request(
            "post",
            f"/subscriptions/{seg(subscription_id)}/change",
            cast_to=Subscription,
            body={
                "priceId": price_id,
                "quantity": quantity,
                "intervalSwitch": interval_switch,
                "prorationBehavior": proration_behavior,
            },
            options=options,
        )

    async def update_payment_method(
        self,
        subscription_id: str,
        *,
        payment_method_reference: Union[str, NotGiven] = NOT_GIVEN,
        checkout_token: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> PaymentMethod:
        """Swap the billing payment method (returns the attached PaymentMethod).
        See :meth:`Subscriptions.update_payment_method`."""
        return await self._client._request(
            "post",
            f"/subscriptions/{seg(subscription_id)}/payment-method",
            cast_to=PaymentMethod,
            body={
                "paymentMethodReference": payment_method_reference,
                "checkoutToken": checkout_token,
            },
            options=options,
        )

    async def retrieve_upcoming_invoice(
        self, subscription_id: str, *, options: Optional[RequestOptions] = None
    ) -> UpcomingInvoice:
        """Preview the next invoice. See :meth:`Subscriptions.retrieve_upcoming_invoice`."""
        return await self._client._request(
            "get",
            f"/subscriptions/{seg(subscription_id)}/upcoming-invoice",
            cast_to=UpcomingInvoice,
            options=options,
        )

    async def apply_discount(
        self, subscription_id: str, *, coupon: str, options: Optional[RequestOptions] = None
    ) -> Discount:
        """Apply a coupon to this subscription only. See :meth:`Subscriptions.apply_discount`."""
        return await self._client._request(
            "post",
            f"/subscriptions/{seg(subscription_id)}/discount",
            cast_to=Discount,
            body={"coupon": coupon},
            options=options,
        )

    async def remove_discount(
        self, subscription_id: str, *, options: Optional[RequestOptions] = None
    ) -> Discount:
        """Remove the subscription's active discount. See :meth:`Subscriptions.remove_discount`."""
        return await self._client._request(
            "delete",
            f"/subscriptions/{seg(subscription_id)}/discount",
            cast_to=Discount,
            options=options,
        )
