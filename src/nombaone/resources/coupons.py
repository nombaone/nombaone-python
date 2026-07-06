"""Coupons — reusable discount rules."""

from __future__ import annotations

from typing import Optional, Union

from .._models import NOT_GIVEN, Kobo, Metadata, Mode, NombaModel, NotGiven, RequestOptions
from .._pagination import AsyncPage, SyncPage
from .._utils import seg
from ._base import AsyncAPIResource, SyncAPIResource

__all__ = ["Coupon", "Coupons", "AsyncCoupons"]


class Coupon(NombaModel):
    """A reusable discount rule.

    Applying a coupon to a customer or subscription creates a
    :class:`~nombaone.Discount` — the coupon is the rule, the discount is one
    application of it.
    """

    #: Always ``"coupon"``.
    domain: str
    #: ``nbo…cpn``
    id: str
    #: The tenant-facing redemption code, e.g. ``LAUNCH20``.
    code: str
    #: ``once`` | ``repeating`` | ``forever``.
    duration: str
    #: Exactly one of ``amount_off_in_kobo`` / ``percent_off`` is non-null.
    amount_off_in_kobo: Optional[Kobo] = None
    percent_off: Optional[float] = None
    duration_in_cycles: Optional[int] = None
    redeem_by: Optional[str] = None
    max_redemptions: Optional[int] = None
    times_redeemed: int
    mode: Mode
    created_at: str


class Coupons(SyncAPIResource):
    """Coupons — discount rules you apply via ``customers.apply_discount`` /
    ``subscriptions.apply_discount``.

    ::

        coupon = nombaone.coupons.create(
            code="LAUNCH20", percent_off=20, duration="repeating", duration_in_cycles=3,
        )
    """

    def create(
        self,
        *,
        code: str,
        duration: str,
        amount_off_in_kobo: Union[Kobo, NotGiven] = NOT_GIVEN,
        percent_off: Union[float, NotGiven] = NOT_GIVEN,
        duration_in_cycles: Union[int, NotGiven] = NOT_GIVEN,
        redeem_by: Union[str, NotGiven] = NOT_GIVEN,
        max_redemptions: Union[int, NotGiven] = NOT_GIVEN,
        metadata: Union[Metadata, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Coupon:
        """Create a coupon.

        Args:
            duration: ``once`` | ``repeating`` | ``forever``.
            amount_off_in_kobo: Fixed discount, **integer kobo** (``₦1.00 == 100``).
            percent_off: Percentage discount, 1–100.
            duration_in_cycles: Required when ``duration`` is ``repeating``.

        Set **exactly one** of ``amount_off_in_kobo`` / ``percent_off``.

        Raises:
            ValidationError: 422 ``COUPON_INVALID_DEFINITION`` — set exactly one of
                ``amount_off_in_kobo`` / ``percent_off``.
        """
        return self._client._request(
            "post",
            "/coupons",
            cast_to=Coupon,
            body={
                "code": code,
                "duration": duration,
                "amountOffInKobo": amount_off_in_kobo,
                "percentOff": percent_off,
                "durationInCycles": duration_in_cycles,
                "redeemBy": redeem_by,
                "maxRedemptions": max_redemptions,
                "metadata": metadata,
            },
            options=options,
        )

    def retrieve(self, coupon_id: str, *, options: Optional[RequestOptions] = None) -> Coupon:
        """Retrieve a coupon by id.

        Raises:
            NotFoundError: 404 ``COUPON_NOT_FOUND``.
        """
        return self._client._request(
            "get", f"/coupons/{seg(coupon_id)}", cast_to=Coupon, options=options
        )

    def update(
        self,
        coupon_id: str,
        *,
        redeem_by: Union[str, NotGiven] = NOT_GIVEN,
        max_redemptions: Union[int, NotGiven] = NOT_GIVEN,
        metadata: Union[Metadata, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Coupon:
        """Update a coupon's redeem-by, max redemptions, or metadata."""
        return self._client._request(
            "patch",
            f"/coupons/{seg(coupon_id)}",
            cast_to=Coupon,
            body={
                "redeemBy": redeem_by,
                "maxRedemptions": max_redemptions,
                "metadata": metadata,
            },
            options=options,
        )

    def list(
        self,
        *,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        cursor: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> SyncPage[Coupon]:
        """List coupons, newest first."""
        return self._client._request_page(
            "get",
            "/coupons",
            item_cast=Coupon,
            query={"limit": limit, "cursor": cursor},
            options=options,
        )


class AsyncCoupons(AsyncAPIResource):
    """Coupons — discount rules (async)."""

    async def create(
        self,
        *,
        code: str,
        duration: str,
        amount_off_in_kobo: Union[Kobo, NotGiven] = NOT_GIVEN,
        percent_off: Union[float, NotGiven] = NOT_GIVEN,
        duration_in_cycles: Union[int, NotGiven] = NOT_GIVEN,
        redeem_by: Union[str, NotGiven] = NOT_GIVEN,
        max_redemptions: Union[int, NotGiven] = NOT_GIVEN,
        metadata: Union[Metadata, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Coupon:
        """Create a coupon. See :meth:`Coupons.create`. Set exactly one of
        ``amount_off_in_kobo`` / ``percent_off``."""
        return await self._client._request(
            "post",
            "/coupons",
            cast_to=Coupon,
            body={
                "code": code,
                "duration": duration,
                "amountOffInKobo": amount_off_in_kobo,
                "percentOff": percent_off,
                "durationInCycles": duration_in_cycles,
                "redeemBy": redeem_by,
                "maxRedemptions": max_redemptions,
                "metadata": metadata,
            },
            options=options,
        )

    async def retrieve(self, coupon_id: str, *, options: Optional[RequestOptions] = None) -> Coupon:
        """Retrieve a coupon by id. See :meth:`Coupons.retrieve`."""
        return await self._client._request(
            "get", f"/coupons/{seg(coupon_id)}", cast_to=Coupon, options=options
        )

    async def update(
        self,
        coupon_id: str,
        *,
        redeem_by: Union[str, NotGiven] = NOT_GIVEN,
        max_redemptions: Union[int, NotGiven] = NOT_GIVEN,
        metadata: Union[Metadata, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Coupon:
        """Update a coupon. See :meth:`Coupons.update`."""
        return await self._client._request(
            "patch",
            f"/coupons/{seg(coupon_id)}",
            cast_to=Coupon,
            body={
                "redeemBy": redeem_by,
                "maxRedemptions": max_redemptions,
                "metadata": metadata,
            },
            options=options,
        )

    async def list(
        self,
        *,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        cursor: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> AsyncPage[Coupon]:
        """List coupons, newest first. See :meth:`Coupons.list`."""
        return await self._client._request_page(
            "get",
            "/coupons",
            item_cast=Coupon,
            query={"limit": limit, "cursor": cursor},
            options=options,
        )
