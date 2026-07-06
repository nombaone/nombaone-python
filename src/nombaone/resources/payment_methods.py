"""Payment methods — cards, mandates, and virtual accounts."""

from __future__ import annotations

from typing import Optional, Union

from .._models import NOT_GIVEN, Kobo, Mode, NombaModel, NotGiven, RequestOptions
from .._pagination import AsyncPage, SyncPage
from .._utils import seg
from ._base import AsyncAPIResource, SyncAPIResource

__all__ = [
    "PaymentMethod",
    "CheckoutSetup",
    "VirtualAccount",
    "PaymentMethods",
    "AsyncPaymentMethods",
]


class PaymentMethod(NombaModel):
    """How a customer pays.

    Card and mandate are **pull** rails (the engine initiates the debit); a
    virtual account is the **push** rail (the customer sends a transfer and the
    engine matches it). Never contains a PAN or token.
    """

    #: Always ``"payment_method"``.
    domain: str
    #: ``nbo…pmt``
    id: str
    customer_id: str
    #: ``card`` | ``mandate`` | ``virtual_account``.
    kind: str
    #: ``setup_pending`` | ``consent_pending`` | ``active`` | ``removed`` | ``expired``.
    status: str
    is_default: bool
    brand: Optional[str] = None
    last4: Optional[str] = None
    exp_month: Optional[int] = None
    exp_year: Optional[int] = None
    mode: Mode
    created_at: str
    updated_at: str


class CheckoutSetup(NombaModel):
    """A hosted-checkout handoff: send the customer to ``checkout_link``."""

    #: Always ``"checkout_setup"``.
    domain: str
    reference: str
    #: The PCI-scoped hosted page where the customer enters their card.
    checkout_link: str


class VirtualAccount(NombaModel):
    """A dedicated NUBAN the customer pushes transfers to."""

    #: Always ``"virtual_account"``.
    domain: str
    reference: str
    bank_name: str
    account_number: str
    account_name: str
    account_ref: str


class PaymentMethods(SyncAPIResource):
    """Payment methods — cards (via hosted checkout), direct-debit mandates (see
    ``nombaone.mandates``), and virtual accounts for the transfer rail."""

    def setup(
        self,
        *,
        customer_ref: str,
        amount_in_kobo: Kobo,
        callback_url: str,
        options: Optional[RequestOptions] = None,
    ) -> CheckoutSetup:
        """Start a hosted-checkout card capture.

        Card entry happens on the PCI hosted page — no card data ever touches your
        servers. The method appears as ``setup_pending`` until the customer
        completes checkout; redirect them to the returned ``checkout_link``.

        Args:
            customer_ref: The customer this card will belong to (``nbo…cus``).
            amount_in_kobo: The validation charge, **integer kobo** (``₦1.00 == 100``).
            callback_url: Where the hosted checkout returns the customer afterwards.

        Example::

            setup = nombaone.payment_methods.setup(
                customer_ref=customer.id, amount_in_kobo=5_000,
                callback_url="https://example.com/billing/return",
            )
            # redirect the customer to setup.checkout_link
        """
        return self._client._request(
            "post",
            "/payment-methods/setup",
            cast_to=CheckoutSetup,
            body={
                "customerRef": customer_ref,
                "amountInKobo": amount_in_kobo,
                "callbackUrl": callback_url,
            },
            options=options,
        )

    def create_virtual_account(
        self,
        *,
        customer_ref: str,
        expected_amount: Union[Kobo, NotGiven] = NOT_GIVEN,
        expiry_date: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> VirtualAccount:
        """Issue a dedicated virtual account (NUBAN) so the customer can pay by transfer.

        The engine matches inbound transfers to invoices by reference and exact
        integer-kobo amount — collection is never instantly final; it completes
        when the transfer arrives and reconciles.
        """
        return self._client._request(
            "post",
            "/payment-methods/virtual-account",
            cast_to=VirtualAccount,
            body={
                "customerRef": customer_ref,
                "expectedAmount": expected_amount,
                "expiryDate": expiry_date,
            },
            options=options,
        )

    def retrieve(
        self, payment_method_id: str, *, options: Optional[RequestOptions] = None
    ) -> PaymentMethod:
        """Retrieve a payment method by id.

        Raises:
            NotFoundError: 404 ``PAYMENT_METHOD_NOT_FOUND``.
        """
        return self._client._request(
            "get",
            f"/payment-methods/{seg(payment_method_id)}",
            cast_to=PaymentMethod,
            options=options,
        )

    def list(
        self,
        *,
        customer_ref: Union[str, NotGiven] = NOT_GIVEN,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        cursor: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> SyncPage[PaymentMethod]:
        """List payment methods, newest first. (Filter name is ``customerRef``.)"""
        return self._client._request_page(
            "get",
            "/payment-methods",
            item_cast=PaymentMethod,
            query={"customerRef": customer_ref, "limit": limit, "cursor": cursor},
            options=options,
        )

    def set_default(
        self, payment_method_id: str, *, options: Optional[RequestOptions] = None
    ) -> PaymentMethod:
        """Make this the customer's default payment method."""
        return self._client._request(
            "post",
            f"/payment-methods/{seg(payment_method_id)}/default",
            cast_to=PaymentMethod,
            body={},
            options=options,
        )

    def remove(
        self, payment_method_id: str, *, options: Optional[RequestOptions] = None
    ) -> PaymentMethod:
        """Detach a payment method.

        Subscriptions still billing against it will need a replacement
        (``SUBSCRIPTION_PAYMENT_METHOD_REQUIRED`` at the next charge otherwise).
        """
        return self._client._request(
            "delete",
            f"/payment-methods/{seg(payment_method_id)}",
            cast_to=PaymentMethod,
            options=options,
        )


class AsyncPaymentMethods(AsyncAPIResource):
    """Payment methods — cards, mandates, and virtual accounts (async)."""

    async def setup(
        self,
        *,
        customer_ref: str,
        amount_in_kobo: Kobo,
        callback_url: str,
        options: Optional[RequestOptions] = None,
    ) -> CheckoutSetup:
        """Start a hosted-checkout card capture. See :meth:`PaymentMethods.setup`."""
        return await self._client._request(
            "post",
            "/payment-methods/setup",
            cast_to=CheckoutSetup,
            body={
                "customerRef": customer_ref,
                "amountInKobo": amount_in_kobo,
                "callbackUrl": callback_url,
            },
            options=options,
        )

    async def create_virtual_account(
        self,
        *,
        customer_ref: str,
        expected_amount: Union[Kobo, NotGiven] = NOT_GIVEN,
        expiry_date: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> VirtualAccount:
        """Issue a dedicated virtual account. See :meth:`PaymentMethods.create_virtual_account`."""
        return await self._client._request(
            "post",
            "/payment-methods/virtual-account",
            cast_to=VirtualAccount,
            body={
                "customerRef": customer_ref,
                "expectedAmount": expected_amount,
                "expiryDate": expiry_date,
            },
            options=options,
        )

    async def retrieve(
        self, payment_method_id: str, *, options: Optional[RequestOptions] = None
    ) -> PaymentMethod:
        """Retrieve a payment method by id. See :meth:`PaymentMethods.retrieve`."""
        return await self._client._request(
            "get",
            f"/payment-methods/{seg(payment_method_id)}",
            cast_to=PaymentMethod,
            options=options,
        )

    async def list(
        self,
        *,
        customer_ref: Union[str, NotGiven] = NOT_GIVEN,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        cursor: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> AsyncPage[PaymentMethod]:
        """List payment methods, newest first. See :meth:`PaymentMethods.list`."""
        return await self._client._request_page(
            "get",
            "/payment-methods",
            item_cast=PaymentMethod,
            query={"customerRef": customer_ref, "limit": limit, "cursor": cursor},
            options=options,
        )

    async def set_default(
        self, payment_method_id: str, *, options: Optional[RequestOptions] = None
    ) -> PaymentMethod:
        """Make this the customer's default. See :meth:`PaymentMethods.set_default`."""
        return await self._client._request(
            "post",
            f"/payment-methods/{seg(payment_method_id)}/default",
            cast_to=PaymentMethod,
            body={},
            options=options,
        )

    async def remove(
        self, payment_method_id: str, *, options: Optional[RequestOptions] = None
    ) -> PaymentMethod:
        """Detach a payment method. See :meth:`PaymentMethods.remove`."""
        return await self._client._request(
            "delete",
            f"/payment-methods/{seg(payment_method_id)}",
            cast_to=PaymentMethod,
            options=options,
        )
