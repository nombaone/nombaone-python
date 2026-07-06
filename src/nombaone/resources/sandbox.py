"""Sandbox — simulation instruments. Sandbox key only; guarded locally."""

from __future__ import annotations

from typing import Optional, Union

from .._exceptions import NombaoneError
from .._models import NOT_GIVEN, Metadata, NombaModel, NotGiven, RequestOptions
from .._utils import seg
from ._base import AsyncAPIResource, SyncAPIResource
from .invoices import Invoice
from .payment_methods import PaymentMethod

__all__ = [
    "AdvanceCycleResult",
    "WebhookSimulation",
    "Sandbox",
    "AsyncSandbox",
]

_LIVE_KEY_MESSAGE = (
    "nombaone.sandbox.* only works with a sandbox key (nbo_sandbox_…) — the /v1/sandbox "
    "endpoints do not exist on the live API. Use your sandbox key to rehearse, then go live "
    "without the sandbox calls."
)


class AdvanceCycleResult(NombaModel):
    """What forcing one billing cycle produced."""

    #: Always ``"advance_cycle_result"``.
    domain: str
    subscription_id: str
    #: The cycle's billing outcome: ``paid`` | ``past_due`` | ``pending`` | ``open``.
    outcome: str
    #: The invoice the cycle produced (or the existing one if already billed).
    invoice: Invoice


class WebhookSimulation(NombaModel):
    """The minted event and how many endpoint deliveries fired."""

    #: Always ``"webhook_simulation"``.
    domain: str
    #: The emitted event's reference (``nbo…evt``).
    event: str
    type: str
    delivered_count: int


class Sandbox(SyncAPIResource):
    """**Sandbox only.** Simulation instruments that make billing outcomes happen on demand.

    These endpoints exist only on the sandbox deployment; calling them with a live
    key raises locally, before any network request.
    """

    def _assert_sandbox(self) -> None:
        if self._client.mode == "live":
            raise NombaoneError(_LIVE_KEY_MESSAGE)

    def create_payment_method(
        self,
        *,
        customer_id: str,
        behavior: Union[str, NotGiven] = NOT_GIVEN,
        kind: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> PaymentMethod:
        """**Sandbox only.** Mint a ready, chargeable test payment method.

        Its ``behavior`` decides every future charge outcome deterministically.

        Args:
            behavior: ``success`` (default) | ``decline_insufficient_funds`` |
                ``decline_expired_card`` | ``decline_do_not_honor`` | ``requires_otp``.
            kind: ``card`` (default) | ``mandate`` (simulates silent direct debit).

        Example::

            method = nombaone.sandbox.create_payment_method(
                customer_id=customer.id, behavior="decline_insufficient_funds",
            )
        """
        self._assert_sandbox()
        return self._client._request(
            "post",
            "/sandbox/payment-methods",
            cast_to=PaymentMethod,
            body={"customerId": customer_id, "behavior": behavior, "kind": kind},
            options=options,
        )

    def advance_cycle(
        self, subscription_id: str, *, options: Optional[RequestOptions] = None
    ) -> AdvanceCycleResult:
        """**Sandbox only.** The test clock: run the subscription's next billing cycle now.

        Runs through the real engine — invoice, charge, ledger, webhooks and all.

        Example::

            result = nombaone.sandbox.advance_cycle(subscription.id)
            print(result.outcome)               # "paid"
            print(result.invoice.total_in_kobo) # the real invoice it produced
        """
        self._assert_sandbox()
        return self._client._request(
            "post",
            f"/sandbox/subscriptions/{seg(subscription_id)}/advance-cycle",
            cast_to=AdvanceCycleResult,
            body={},
            options=options,
        )

    def simulate_webhook(
        self,
        *,
        type: str,
        payload: Union[Metadata, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> WebhookSimulation:
        """**Sandbox only.** Emit a real, signed catalog event to your registered endpoints.

        The genuine pipeline (real secret, real signature, real retries), not a
        mock. The sandbox sends no organic webhooks; this is how you rehearse your
        handler.

        Args:
            type: Any catalog event type, e.g. ``invoice.payment_failed``.
            payload: Shapes the delivery's ``data`` object.

        Example::

            nombaone.sandbox.simulate_webhook(
                type="invoice.payment_failed",
                payload={"reference": invoice.id, "reason": "insufficient_funds"},
            )
        """
        self._assert_sandbox()
        return self._client._request(
            "post",
            "/sandbox/webhooks/simulate",
            cast_to=WebhookSimulation,
            body={"type": type, "payload": payload},
            options=options,
        )


class AsyncSandbox(AsyncAPIResource):
    """**Sandbox only.** Simulation instruments (async). Guarded against live keys locally."""

    def _assert_sandbox(self) -> None:
        if self._client.mode == "live":
            raise NombaoneError(_LIVE_KEY_MESSAGE)

    async def create_payment_method(
        self,
        *,
        customer_id: str,
        behavior: Union[str, NotGiven] = NOT_GIVEN,
        kind: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> PaymentMethod:
        """**Sandbox only.** Mint a deterministic test payment method. See
        :meth:`Sandbox.create_payment_method`."""
        self._assert_sandbox()
        return await self._client._request(
            "post",
            "/sandbox/payment-methods",
            cast_to=PaymentMethod,
            body={"customerId": customer_id, "behavior": behavior, "kind": kind},
            options=options,
        )

    async def advance_cycle(
        self, subscription_id: str, *, options: Optional[RequestOptions] = None
    ) -> AdvanceCycleResult:
        """**Sandbox only.** Run the next billing cycle now. See :meth:`Sandbox.advance_cycle`."""
        self._assert_sandbox()
        return await self._client._request(
            "post",
            f"/sandbox/subscriptions/{seg(subscription_id)}/advance-cycle",
            cast_to=AdvanceCycleResult,
            body={},
            options=options,
        )

    async def simulate_webhook(
        self,
        *,
        type: str,
        payload: Union[Metadata, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> WebhookSimulation:
        """**Sandbox only.** Emit a real signed event. See :meth:`Sandbox.simulate_webhook`."""
        self._assert_sandbox()
        return await self._client._request(
            "post",
            "/sandbox/webhooks/simulate",
            cast_to=WebhookSimulation,
            body={"type": type, "payload": payload},
            options=options,
        )
