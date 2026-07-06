"""Prices — the amounts and cadences plans are sold at."""

from __future__ import annotations

from typing import Optional, Union

from .._models import NOT_GIVEN, Kobo, Metadata, Mode, NombaModel, NotGiven, RequestOptions
from .._pagination import AsyncPage, SyncPage
from .._utils import seg
from ._base import AsyncAPIResource, SyncAPIResource

__all__ = ["Price", "Prices", "AsyncPrices"]


class Price(NombaModel):
    """How much a plan costs per billing interval.

    Prices are **immutable** once created — to change pricing, create a new price
    and deactivate the old one. Existing subscriptions keep the price they were
    sold at.
    """

    #: Always ``"price"``.
    domain: str
    #: ``nbo…prc``
    id: str
    plan_id: str
    #: Amount per unit per interval, integer kobo (``₦1.00 == 100``).
    unit_amount_in_kobo: Kobo
    #: Always ``"NGN"``.
    currency: str
    #: ``day`` | ``week`` | ``month`` | ``year``.
    interval: str
    interval_count: int
    #: ``licensed`` | ``metered``.
    usage_type: str
    #: ``per_unit`` | ``tiered``.
    billing_scheme: str
    trial_period_days: int
    active: bool
    metadata: Metadata = {}
    mode: Mode
    created_at: str


class Prices(SyncAPIResource):
    """Prices — read and deactivate. Create and list them under a plan via
    ``nombaone.plans.prices``."""

    def retrieve(self, price_id: str, *, options: Optional[RequestOptions] = None) -> Price:
        """Retrieve a price by id.

        Raises:
            NotFoundError: 404 ``PRICE_NOT_FOUND``.
        """
        return self._client._request(
            "get", f"/prices/{seg(price_id)}", cast_to=Price, options=options
        )

    def list(
        self,
        *,
        plan_ref: Union[str, NotGiven] = NOT_GIVEN,
        active: Union[bool, NotGiven] = NOT_GIVEN,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        cursor: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> SyncPage[Price]:
        """List prices across all plans, newest first.

        Args:
            plan_ref: Filter to one plan's prices (``nbo…pln``). (Wire filter name
                is ``planRef``, not ``planId``.)
            active: Filter by the active flag.

        Example::

            page = nombaone.prices.list(plan_ref=plan.id, active=True)
        """
        return self._client._request_page(
            "get",
            "/prices",
            item_cast=Price,
            query={"planRef": plan_ref, "active": active, "limit": limit, "cursor": cursor},
            options=options,
        )

    def deactivate(self, price_id: str, *, options: Optional[RequestOptions] = None) -> Price:
        """Deactivate a price so no new subscriptions can be created against it.

        Existing subscriptions are unaffected — prices are immutable history.

        Raises:
            ConflictError: 409 ``PRICE_ALREADY_INACTIVE``.
        """
        return self._client._request(
            "post", f"/prices/{seg(price_id)}/deactivate", cast_to=Price, body={}, options=options
        )


class AsyncPrices(AsyncAPIResource):
    """Prices — read and deactivate (async). Create/list via ``nombaone.plans.prices``."""

    async def retrieve(self, price_id: str, *, options: Optional[RequestOptions] = None) -> Price:
        """Retrieve a price by id. See :meth:`Prices.retrieve`."""
        return await self._client._request(
            "get", f"/prices/{seg(price_id)}", cast_to=Price, options=options
        )

    async def list(
        self,
        *,
        plan_ref: Union[str, NotGiven] = NOT_GIVEN,
        active: Union[bool, NotGiven] = NOT_GIVEN,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        cursor: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> AsyncPage[Price]:
        """List prices across all plans, newest first. See :meth:`Prices.list`."""
        return await self._client._request_page(
            "get",
            "/prices",
            item_cast=Price,
            query={"planRef": plan_ref, "active": active, "limit": limit, "cursor": cursor},
            options=options,
        )

    async def deactivate(self, price_id: str, *, options: Optional[RequestOptions] = None) -> Price:
        """Deactivate a price. See :meth:`Prices.deactivate`."""
        return await self._client._request(
            "post", f"/prices/{seg(price_id)}/deactivate", cast_to=Price, body={}, options=options
        )
