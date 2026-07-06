"""Plans — your catalog. Prices (amount + cadence) nest underneath."""

from __future__ import annotations

from typing import Any, Optional, Union

from .._models import NOT_GIVEN, Kobo, Metadata, Mode, NombaModel, NotGiven, RequestOptions
from .._pagination import AsyncPage, SyncPage
from .._utils import seg
from ._base import AsyncAPIResource, SyncAPIResource
from .prices import Price

__all__ = ["Plan", "Plans", "AsyncPlans", "PlanPrices", "AsyncPlanPrices"]


class Plan(NombaModel):
    """What you sell — "Pro", "Starter".

    A plan holds the name and description; its prices (amount + cadence) live
    underneath it.
    """

    #: Always ``"plan"``.
    domain: str
    #: ``nbo…pln``
    id: str
    #: Unique within your organization (``PLAN_NAME_TAKEN`` on reuse).
    name: str
    description: Optional[str] = None
    #: ``active`` | ``archived``.
    status: str
    metadata: Metadata = {}
    mode: Mode
    created_at: str
    updated_at: str


def _price_body(
    unit_amount_in_kobo: Kobo,
    interval: str,
    interval_count: Union[int, NotGiven],
    usage_type: Union[str, NotGiven],
    billing_scheme: Union[str, NotGiven],
    trial_period_days: Union[int, NotGiven],
    metadata: Union[Metadata, NotGiven],
) -> dict[str, Any]:
    return {
        "unitAmountInKobo": unit_amount_in_kobo,
        "interval": interval,
        "intervalCount": interval_count,
        "usageType": usage_type,
        "billingScheme": billing_scheme,
        "trialPeriodDays": trial_period_days,
        "metadata": metadata,
    }


class PlanPrices(SyncAPIResource):
    """Prices nested under a plan (create/list); see ``nombaone.prices`` for reads."""

    def create(
        self,
        plan_id: str,
        *,
        unit_amount_in_kobo: Kobo,
        interval: str,
        interval_count: Union[int, NotGiven] = NOT_GIVEN,
        usage_type: Union[str, NotGiven] = NOT_GIVEN,
        billing_scheme: Union[str, NotGiven] = NOT_GIVEN,
        trial_period_days: Union[int, NotGiven] = NOT_GIVEN,
        metadata: Union[Metadata, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Price:
        """Create a price under a plan. Prices are immutable once created.

        Args:
            unit_amount_in_kobo: Amount per unit per interval, **integer kobo**
                (``₦1.00 == 100``). ``250_000`` is ₦2,500 — not ₦250,000.
            interval: ``day`` | ``week`` | ``month`` | ``year``.
            interval_count: Bill every N intervals (default ``1``).

        Example::

            price = nombaone.plans.prices.create(
                plan.id, unit_amount_in_kobo=250_000, interval="month",
            )
        """
        return self._client._request(
            "post",
            f"/plans/{seg(plan_id)}/prices",
            cast_to=Price,
            body=_price_body(
                unit_amount_in_kobo,
                interval,
                interval_count,
                usage_type,
                billing_scheme,
                trial_period_days,
                metadata,
            ),
            options=options,
        )

    def list(
        self,
        plan_id: str,
        *,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        cursor: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> SyncPage[Price]:
        """List a plan's prices, newest first."""
        return self._client._request_page(
            "get",
            f"/plans/{seg(plan_id)}/prices",
            item_cast=Price,
            query={"limit": limit, "cursor": cursor},
            options=options,
        )


class AsyncPlanPrices(AsyncAPIResource):
    """Prices nested under a plan (async)."""

    async def create(
        self,
        plan_id: str,
        *,
        unit_amount_in_kobo: Kobo,
        interval: str,
        interval_count: Union[int, NotGiven] = NOT_GIVEN,
        usage_type: Union[str, NotGiven] = NOT_GIVEN,
        billing_scheme: Union[str, NotGiven] = NOT_GIVEN,
        trial_period_days: Union[int, NotGiven] = NOT_GIVEN,
        metadata: Union[Metadata, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Price:
        """Create a price under a plan. See :meth:`PlanPrices.create`.

        ``unit_amount_in_kobo`` is **integer kobo** (``₦1.00 == 100``).
        """
        return await self._client._request(
            "post",
            f"/plans/{seg(plan_id)}/prices",
            cast_to=Price,
            body=_price_body(
                unit_amount_in_kobo,
                interval,
                interval_count,
                usage_type,
                billing_scheme,
                trial_period_days,
                metadata,
            ),
            options=options,
        )

    async def list(
        self,
        plan_id: str,
        *,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        cursor: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> AsyncPage[Price]:
        """List a plan's prices, newest first. See :meth:`PlanPrices.list`."""
        return await self._client._request_page(
            "get",
            f"/plans/{seg(plan_id)}/prices",
            item_cast=Price,
            query={"limit": limit, "cursor": cursor},
            options=options,
        )


class Plans(SyncAPIResource):
    """Plans — your catalog.

    ::

        plan = nombaone.plans.create(name="Pro")
        price = nombaone.plans.prices.create(
            plan.id, unit_amount_in_kobo=250_000, interval="month",
        )
    """

    def __init__(self, client) -> None:  # type: ignore[no-untyped-def]
        super().__init__(client)
        #: Prices nested under a plan.
        self.prices = PlanPrices(client)

    def create(
        self,
        *,
        name: str,
        description: Union[str, NotGiven] = NOT_GIVEN,
        metadata: Union[Metadata, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Plan:
        """Create a plan.

        Raises:
            ConflictError: 409 ``PLAN_NAME_TAKEN``.

        Example::

            plan = nombaone.plans.create(name="Pro")
        """
        return self._client._request(
            "post",
            "/plans",
            cast_to=Plan,
            body={"name": name, "description": description, "metadata": metadata},
            options=options,
        )

    def retrieve(self, plan_id: str, *, options: Optional[RequestOptions] = None) -> Plan:
        """Retrieve a plan by id.

        Raises:
            NotFoundError: 404 ``PLAN_NOT_FOUND``.
        """
        return self._client._request("get", f"/plans/{seg(plan_id)}", cast_to=Plan, options=options)

    def update(
        self,
        plan_id: str,
        *,
        name: Union[str, NotGiven] = NOT_GIVEN,
        description: Union[str, None, NotGiven] = NOT_GIVEN,
        metadata: Union[Metadata, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Plan:
        """Update a plan's mutable fields. At least one field is required.

        Pass ``description=None`` to clear it.
        """
        return self._client._request(
            "patch",
            f"/plans/{seg(plan_id)}",
            cast_to=Plan,
            body={"name": name, "description": description, "metadata": metadata},
            options=options,
        )

    def list(
        self,
        *,
        status: Union[str, NotGiven] = NOT_GIVEN,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        cursor: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> SyncPage[Plan]:
        """List plans, newest first. Filter by ``status`` (``active`` | ``archived``)."""
        return self._client._request_page(
            "get",
            "/plans",
            item_cast=Plan,
            query={"status": status, "limit": limit, "cursor": cursor},
            options=options,
        )

    def archive(self, plan_id: str, *, options: Optional[RequestOptions] = None) -> Plan:
        """Archive a plan — it stops being subscribable but its history stays.

        Raises:
            ConflictError: 409 ``PLAN_ALREADY_ARCHIVED``.
            ConflictError: 409 ``PLAN_HAS_ACTIVE_SUBSCRIBERS`` — migrate or cancel
                those subscriptions first.
        """
        return self._client._request(
            "post", f"/plans/{seg(plan_id)}/archive", cast_to=Plan, body={}, options=options
        )


class AsyncPlans(AsyncAPIResource):
    """Plans — your catalog (async).

    ::

        plan = await nombaone.plans.create(name="Pro")
    """

    def __init__(self, client) -> None:  # type: ignore[no-untyped-def]
        super().__init__(client)
        #: Prices nested under a plan.
        self.prices = AsyncPlanPrices(client)

    async def create(
        self,
        *,
        name: str,
        description: Union[str, NotGiven] = NOT_GIVEN,
        metadata: Union[Metadata, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Plan:
        """Create a plan. See :meth:`Plans.create`."""
        return await self._client._request(
            "post",
            "/plans",
            cast_to=Plan,
            body={"name": name, "description": description, "metadata": metadata},
            options=options,
        )

    async def retrieve(self, plan_id: str, *, options: Optional[RequestOptions] = None) -> Plan:
        """Retrieve a plan by id. See :meth:`Plans.retrieve`."""
        return await self._client._request(
            "get", f"/plans/{seg(plan_id)}", cast_to=Plan, options=options
        )

    async def update(
        self,
        plan_id: str,
        *,
        name: Union[str, NotGiven] = NOT_GIVEN,
        description: Union[str, None, NotGiven] = NOT_GIVEN,
        metadata: Union[Metadata, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Plan:
        """Update a plan's mutable fields. See :meth:`Plans.update`."""
        return await self._client._request(
            "patch",
            f"/plans/{seg(plan_id)}",
            cast_to=Plan,
            body={"name": name, "description": description, "metadata": metadata},
            options=options,
        )

    async def list(
        self,
        *,
        status: Union[str, NotGiven] = NOT_GIVEN,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        cursor: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> AsyncPage[Plan]:
        """List plans, newest first. See :meth:`Plans.list`."""
        return await self._client._request_page(
            "get",
            "/plans",
            item_cast=Plan,
            query={"status": status, "limit": limit, "cursor": cursor},
            options=options,
        )

    async def archive(self, plan_id: str, *, options: Optional[RequestOptions] = None) -> Plan:
        """Archive a plan. See :meth:`Plans.archive`."""
        return await self._client._request(
            "post", f"/plans/{seg(plan_id)}/archive", cast_to=Plan, body={}, options=options
        )
