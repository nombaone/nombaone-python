"""Invoices — what billing cycles produced (read + void)."""

from __future__ import annotations

from typing import Optional, Union

from .._models import NOT_GIVEN, Kobo, Mode, NombaModel, NotGiven, RequestOptions
from .._pagination import AsyncPage, SyncPage
from .._utils import seg
from ._base import AsyncAPIResource, SyncAPIResource
from ._shared import InvoiceLineItem

__all__ = ["Invoice", "Invoices", "AsyncInvoices"]


class Invoice(NombaModel):
    """What a billing cycle produced.

    You never create invoices — subscription cycles do; amounts are locked at
    finalization. All amounts are integer kobo.
    """

    #: Always ``"invoice"``.
    domain: str
    #: ``nbo…inv``
    id: str
    customer_id: str
    subscription_id: Optional[str] = None
    #: ``draft`` | ``open`` | ``partially_paid`` | ``paid`` | ``void`` | ``uncollectible``.
    status: str
    #: ``subscription_create`` | ``subscription_cycle`` | ``subscription_update`` | ``manual``.
    billing_reason: str
    subtotal_in_kobo: Kobo
    discount_total_in_kobo: Kobo
    credit_total_in_kobo: Kobo
    total_in_kobo: Kobo
    amount_due_in_kobo: Kobo
    amount_paid_in_kobo: Kobo
    amount_remaining_in_kobo: Kobo
    #: Always ``"NGN"``.
    currency: str
    period_start: Optional[str] = None
    period_end: Optional[str] = None
    due_date: Optional[str] = None
    line_items: list[InvoiceLineItem] = []
    finalized_at: Optional[str] = None
    paid_at: Optional[str] = None
    voided_at: Optional[str] = None
    mode: Mode
    created_at: str


class Invoices(SyncAPIResource):
    """Invoices — read what the billing engine produced; void what should never be collected."""

    def retrieve(self, invoice_id: str, *, options: Optional[RequestOptions] = None) -> Invoice:
        """Retrieve an invoice by id.

        Raises:
            NotFoundError: 404 ``INVOICE_NOT_FOUND``.
        """
        return self._client._request(
            "get", f"/invoices/{seg(invoice_id)}", cast_to=Invoice, options=options
        )

    def list(
        self,
        *,
        customer_id: Union[str, NotGiven] = NOT_GIVEN,
        subscription_id: Union[str, NotGiven] = NOT_GIVEN,
        status: Union[str, NotGiven] = NOT_GIVEN,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        cursor: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> SyncPage[Invoice]:
        """List invoices, newest first.

        Args:
            status: The list filter accepts ``draft`` | ``open`` | ``paid`` |
                ``void`` | ``uncollectible`` only (no ``partially_paid``, though
                invoice objects can carry that status).

        Example::

            for invoice in nombaone.invoices.list(status="open"):
                print(invoice.id, invoice.amount_due_in_kobo)
        """
        return self._client._request_page(
            "get",
            "/invoices",
            item_cast=Invoice,
            query={
                "customerId": customer_id,
                "subscriptionId": subscription_id,
                "status": status,
                "limit": limit,
                "cursor": cursor,
            },
            options=options,
        )

    def void(
        self,
        invoice_id: str,
        *,
        comment: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Invoice:
        """Void an open, unpaid invoice.

        Paid invoices can't be voided — refund the settlement instead.

        Raises:
            ConflictError: 409 ``INVOICE_NOT_VOIDABLE``.
            ConflictError: 409 ``INVOICE_ALREADY_PAID``.
        """
        return self._client._request(
            "post",
            f"/invoices/{seg(invoice_id)}/void",
            cast_to=Invoice,
            body={"comment": comment},
            options=options,
        )


class AsyncInvoices(AsyncAPIResource):
    """Invoices — read + void (async)."""

    async def retrieve(
        self, invoice_id: str, *, options: Optional[RequestOptions] = None
    ) -> Invoice:
        """Retrieve an invoice by id. See :meth:`Invoices.retrieve`."""
        return await self._client._request(
            "get", f"/invoices/{seg(invoice_id)}", cast_to=Invoice, options=options
        )

    async def list(
        self,
        *,
        customer_id: Union[str, NotGiven] = NOT_GIVEN,
        subscription_id: Union[str, NotGiven] = NOT_GIVEN,
        status: Union[str, NotGiven] = NOT_GIVEN,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        cursor: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> AsyncPage[Invoice]:
        """List invoices, newest first. See :meth:`Invoices.list`."""
        return await self._client._request_page(
            "get",
            "/invoices",
            item_cast=Invoice,
            query={
                "customerId": customer_id,
                "subscriptionId": subscription_id,
                "status": status,
                "limit": limit,
                "cursor": cursor,
            },
            options=options,
        )

    async def void(
        self,
        invoice_id: str,
        *,
        comment: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Invoice:
        """Void an open, unpaid invoice. See :meth:`Invoices.void`."""
        return await self._client._request(
            "post",
            f"/invoices/{seg(invoice_id)}/void",
            cast_to=Invoice,
            body={"comment": comment},
            options=options,
        )
