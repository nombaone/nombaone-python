"""Settlements — where collected money lands, and how it leaves (refunds, payouts)."""

from __future__ import annotations

from typing import Optional, Union

from .._models import NOT_GIVEN, Kobo, NombaModel, NotGiven, RequestOptions
from .._pagination import AsyncPage, SyncPage
from .._utils import seg
from ._base import AsyncAPIResource, SyncAPIResource

__all__ = [
    "Settlement",
    "Refund",
    "Payout",
    "Escrow",
    "Settlements",
    "AsyncSettlements",
]


class Settlement(NombaModel):
    """The integer-kobo split of one collection into fee + tenant share."""

    #: Always ``"settlement"``.
    domain: str
    #: ``nbo…stl``
    id: str
    invoice_reference: Optional[str] = None
    sub_account_ref: str
    split_reference: Optional[str] = None
    merchant_tx_ref: str
    gross_in_kobo: Kobo
    #: Non-refundable.
    platform_fee_in_kobo: Kobo
    net_to_tenant_in_kobo: Kobo
    #: ``pending`` | ``settled`` | ``reconciled`` | ``failed`` | ``refunded``.
    status: str
    created_at: str


class Refund(NombaModel):
    """A refund of a settlement's tenant share (the platform fee stays)."""

    #: Always ``"refund"``.
    domain: str
    #: ``nbo…ref``
    id: str
    settlement_reference: str
    sub_account_ref: str
    amount_in_kobo: Kobo
    #: ``pending`` | ``ledger_only`` | ``succeeded`` | ``failed``.
    status: str
    provider_reference: Optional[str] = None
    created_at: str


class Payout(NombaModel):
    """A withdrawal of settled funds to your bank account."""

    #: Always ``"payout"``.
    domain: str
    #: ``nbo…pay``
    id: str
    sub_account_ref: str
    amount_in_kobo: Kobo
    bank_code: str
    account_number: str
    resolved_account_name: Optional[str] = None
    #: ``pending`` | ``ledger_posted`` | ``succeeded`` | ``failed``.
    status: str
    provider_reference: Optional[str] = None
    failure_reason: Optional[str] = None
    created_at: str


class Escrow(NombaModel):
    """Your escrow lock and what is actually withdrawable right now."""

    #: Always ``"escrow"``.
    domain: str
    locked_in_kobo: Kobo
    since: str
    balance_in_kobo: Kobo
    min_withdrawable_in_kobo: Kobo
    available_in_kobo: Kobo


class Settlements(SyncAPIResource):
    """Settlements — where collected money lands, and how it leaves under the escrow lock."""

    def retrieve(
        self, settlement_id: str, *, options: Optional[RequestOptions] = None
    ) -> Settlement:
        """Retrieve a settlement by id.

        Raises:
            NotFoundError: 404 ``SETTLEMENT_NOT_FOUND``.
        """
        return self._client._request(
            "get", f"/settlements/{seg(settlement_id)}", cast_to=Settlement, options=options
        )

    def list(
        self,
        *,
        status: Union[str, NotGiven] = NOT_GIVEN,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        cursor: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> SyncPage[Settlement]:
        """List settlements, newest first."""
        return self._client._request_page(
            "get",
            "/settlements",
            item_cast=Settlement,
            query={"status": status, "limit": limit, "cursor": cursor},
            options=options,
        )

    def retrieve_escrow(self, *, options: Optional[RequestOptions] = None) -> Escrow:
        """Your escrow lock and available-to-withdraw balance."""
        return self._client._request("get", "/settlements/escrow", cast_to=Escrow, options=options)

    def refund(
        self,
        settlement_id: str,
        *,
        amount_in_kobo: Union[Kobo, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Refund:
        """Refund a settlement's tenant share. The platform fee is never refunded.

        **Money moves here.** The SDK sends an ``Idempotency-Key`` automatically,
        but pass your own stable ``options=RequestOptions(idempotency_key=…)`` so a
        retry from a *new process* cannot refund twice.

        Args:
            amount_in_kobo: **Integer kobo**. Defaults to the full remaining
                refundable amount.

        Raises:
            ConflictError: 409 ``REFUND_ALREADY_REFUNDED``.
            ValidationError: 422 ``REFUND_AMOUNT_EXCEEDS_NET``.
        """
        return self._client._request(
            "post",
            f"/settlements/{seg(settlement_id)}/refund",
            cast_to=Refund,
            body={"amountInKobo": amount_in_kobo},
            options=options,
        )

    def create_payout(
        self,
        *,
        amount_in_kobo: Kobo,
        bank_code: str,
        account_number: str,
        options: Optional[RequestOptions] = None,
    ) -> Payout:
        """Withdraw settled funds to your bank account.

        **Money moves here, and the ``Idempotency-Key`` doubles as the payout's
        durable ``merchantTxRef``.** Always pass an explicit, stable
        ``options=RequestOptions(idempotency_key=…)`` (e.g. your own payout id) — an
        auto-generated key protects SDK-level retries, but a brand-new process
        retrying with a fresh key would create a **second payout**.

        Args:
            amount_in_kobo: **Integer kobo** (``₦1.00 == 100``).
            bank_code: CBN 3-digit bank code.

        Raises:
            ConflictError: 409 ``ESCROW_LOCKED``.
            ValidationError: 422 ``PAYOUT_EXCEEDS_AVAILABLE``.

        Example::

            payout = nombaone.settlements.create_payout(
                amount_in_kobo=5_000_000, bank_code="058", account_number="0123456789",
                options=RequestOptions(idempotency_key=f"payout-{my_payout_row.id}"),
            )
        """
        return self._client._request(
            "post",
            "/settlements/payout",
            cast_to=Payout,
            body={
                "amountInKobo": amount_in_kobo,
                "bankCode": bank_code,
                "accountNumber": account_number,
            },
            options=options,
        )


class AsyncSettlements(AsyncAPIResource):
    """Settlements — refunds and payouts under escrow (async)."""

    async def retrieve(
        self, settlement_id: str, *, options: Optional[RequestOptions] = None
    ) -> Settlement:
        """Retrieve a settlement by id. See :meth:`Settlements.retrieve`."""
        return await self._client._request(
            "get", f"/settlements/{seg(settlement_id)}", cast_to=Settlement, options=options
        )

    async def list(
        self,
        *,
        status: Union[str, NotGiven] = NOT_GIVEN,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        cursor: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> AsyncPage[Settlement]:
        """List settlements, newest first. See :meth:`Settlements.list`."""
        return await self._client._request_page(
            "get",
            "/settlements",
            item_cast=Settlement,
            query={"status": status, "limit": limit, "cursor": cursor},
            options=options,
        )

    async def retrieve_escrow(self, *, options: Optional[RequestOptions] = None) -> Escrow:
        """Your escrow lock and available balance. See :meth:`Settlements.retrieve_escrow`."""
        return await self._client._request(
            "get", "/settlements/escrow", cast_to=Escrow, options=options
        )

    async def refund(
        self,
        settlement_id: str,
        *,
        amount_in_kobo: Union[Kobo, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Refund:
        """Refund a settlement's tenant share. See :meth:`Settlements.refund`."""
        return await self._client._request(
            "post",
            f"/settlements/{seg(settlement_id)}/refund",
            cast_to=Refund,
            body={"amountInKobo": amount_in_kobo},
            options=options,
        )

    async def create_payout(
        self,
        *,
        amount_in_kobo: Kobo,
        bank_code: str,
        account_number: str,
        options: Optional[RequestOptions] = None,
    ) -> Payout:
        """Withdraw settled funds. See :meth:`Settlements.create_payout` — pass a
        stable ``idempotency_key`` (it is the payout's durable ``merchantTxRef``)."""
        return await self._client._request(
            "post",
            "/settlements/payout",
            cast_to=Payout,
            body={
                "amountInKobo": amount_in_kobo,
                "bankCode": bank_code,
                "accountNumber": account_number,
            },
            options=options,
        )
