"""Customers — the people and businesses you bill."""

from __future__ import annotations

from typing import Optional, Union

from .._models import (
    NOT_GIVEN,
    Kobo,
    Metadata,
    Mode,
    NombaModel,
    NotGiven,
    RequestOptions,
)
from .._pagination import AsyncPage, SyncPage
from .._utils import seg
from ._base import AsyncAPIResource, SyncAPIResource
from ._shared import Discount

__all__ = [
    "Customer",
    "CreditGrant",
    "CreditBalance",
    "Customers",
    "AsyncCustomers",
]


class Customer(NombaModel):
    """A subscriber — the person or business you bill."""

    #: Always ``"customer"``.
    domain: str
    #: ``nbo…cus``
    id: str
    #: Unique within your organization and environment.
    email: str
    name: str
    phone: Optional[str] = None
    metadata: Metadata = {}
    #: ``sandbox`` | ``live``.
    mode: Mode
    created_at: str
    updated_at: str


class CreditGrant(NombaModel):
    """A grant of credit that future invoices draw down before charging any rail."""

    #: Always ``"credit_grant"``.
    domain: str
    #: ``nbo…crg``
    id: str
    customer_id: str
    #: Original granted amount, integer kobo (``₦1.00 == 100``).
    amount_in_kobo: Kobo
    #: What is left to consume, integer kobo.
    remaining_in_kobo: Kobo
    #: ``downgrade_proration`` | ``manual`` | ``goodwill`` | ``coupon``.
    source: str
    source_reference: Optional[str] = None
    mode: Mode
    voided_at: Optional[str] = None
    created_at: str


class CreditBalance(NombaModel):
    """A customer's live credit position: total balance plus the grants behind it."""

    #: Always ``"credit_balance"``.
    domain: str
    customer_id: str
    #: Sum of remaining credit across active grants, integer kobo.
    balance_in_kobo: Kobo
    grants: list[CreditGrant] = []


class Customers(SyncAPIResource):
    """Customers — the people and businesses you bill.

    ::

        customer = nombaone.customers.create(
            email="ada@example.com", name="Ada Lovelace",
        )
    """

    def create(
        self,
        *,
        email: str,
        name: str,
        phone: Union[str, NotGiven] = NOT_GIVEN,
        metadata: Union[Metadata, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Customer:
        """Create a customer.

        Args:
            email: Unique per organization + environment (``CUSTOMER_EMAIL_TAKEN`` on reuse).
            name: The customer's display name.
            phone: Optional phone number.
            metadata: Arbitrary JSON annotations.

        Raises:
            ValidationError: 422 ``CLIENT_VALIDATION_FAILED`` — see ``err.fields``.
            ConflictError: 409 ``CUSTOMER_EMAIL_TAKEN`` — reuse the existing customer instead.

        Example::

            customer = nombaone.customers.create(
                email="ada@example.com",
                name="Ada Lovelace",
                metadata={"crm_id": "crm_812"},
            )
            print(customer.id)  # "nbo…cus"
        """
        return self._client._request(
            "post",
            "/customers",
            cast_to=Customer,
            body={"email": email, "name": name, "phone": phone, "metadata": metadata},
            options=options,
        )

    def retrieve(self, customer_id: str, *, options: Optional[RequestOptions] = None) -> Customer:
        """Retrieve a customer by id.

        Raises:
            NotFoundError: 404 ``CUSTOMER_NOT_FOUND`` — check the id and that your key
                matches the environment the customer was created in.
        """
        return self._client._request(
            "get", f"/customers/{seg(customer_id)}", cast_to=Customer, options=options
        )

    def update(
        self,
        customer_id: str,
        *,
        name: Union[str, NotGiven] = NOT_GIVEN,
        phone: Union[str, None, NotGiven] = NOT_GIVEN,
        metadata: Union[Metadata, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Customer:
        """Update a customer's mutable fields. At least one field is required.

        Pass ``phone=None`` to clear the number; omitting it leaves it untouched.

        Example::

            nombaone.customers.update(customer.id, phone="+2348012345678")
        """
        return self._client._request(
            "patch",
            f"/customers/{seg(customer_id)}",
            cast_to=Customer,
            body={"name": name, "phone": phone, "metadata": metadata},
            options=options,
        )

    def list(
        self,
        *,
        email: Union[str, NotGiven] = NOT_GIVEN,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        cursor: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> SyncPage[Customer]:
        """List customers, newest first.

        Iterate the returned page to walk every customer across every page.

        Example::

            for customer in nombaone.customers.list():
                print(customer.email)  # pages are fetched for you
        """
        return self._client._request_page(
            "get",
            "/customers",
            item_cast=Customer,
            query={"email": email, "limit": limit, "cursor": cursor},
            options=options,
        )

    def apply_discount(
        self, customer_id: str, *, coupon: str, options: Optional[RequestOptions] = None
    ) -> Discount:
        """Apply a coupon to a customer.

        The resulting discount shapes every future invoice for the customer until
        it ends or is removed.

        Args:
            coupon: A coupon id (``nbo…cpn``) or its code (e.g. ``LAUNCH20``).

        Raises:
            NotFoundError: 404 ``COUPON_NOT_FOUND``.
            ConflictError: 409 ``COUPON_ALREADY_APPLIED``.

        Example::

            discount = nombaone.customers.apply_discount(customer.id, coupon="LAUNCH20")
        """
        return self._client._request(
            "post",
            f"/customers/{seg(customer_id)}/discount",
            cast_to=Discount,
            body={"coupon": coupon},
            options=options,
        )

    def remove_discount(
        self, customer_id: str, *, options: Optional[RequestOptions] = None
    ) -> Discount:
        """Remove the customer's active discount. Returns the ended discount."""
        return self._client._request(
            "delete",
            f"/customers/{seg(customer_id)}/discount",
            cast_to=Discount,
            options=options,
        )

    def grant_credit(
        self,
        customer_id: str,
        *,
        amount_in_kobo: Kobo,
        source: Union[str, NotGiven] = NOT_GIVEN,
        source_reference: Union[str, NotGiven] = NOT_GIVEN,
        metadata: Union[Metadata, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> CreditGrant:
        """Grant credit to a customer.

        Credit is drawn down oldest-grant-first by future invoices **before** any
        payment rail is charged. This moves money-shaped state, so the SDK sends an
        ``Idempotency-Key`` automatically (override it via
        ``options=RequestOptions(idempotency_key=…)`` to stay idempotent across
        process restarts).

        Args:
            amount_in_kobo: Amount to grant, **integer kobo** (``₦1.00 == 100``).
                ``250_000`` is ₦2,500 — not ₦250,000. Multiply naira by 100 exactly
                once, at the edge of your system.
            source: ``manual`` (default) or ``goodwill``.
            source_reference: Your own reference (support ticket, promo id, …).

        Example::

            nombaone.customers.grant_credit(
                customer.id, amount_in_kobo=250_000, source="goodwill",
            )
        """
        return self._client._request(
            "post",
            f"/customers/{seg(customer_id)}/credit",
            cast_to=CreditGrant,
            body={
                "amountInKobo": amount_in_kobo,
                "source": source,
                "sourceReference": source_reference,
                "metadata": metadata,
            },
            options=options,
        )

    def retrieve_credit_balance(
        self, customer_id: str, *, options: Optional[RequestOptions] = None
    ) -> CreditBalance:
        """Retrieve the customer's credit balance and the grants behind it."""
        return self._client._request(
            "get",
            f"/customers/{seg(customer_id)}/credit",
            cast_to=CreditBalance,
            options=options,
        )

    def void_credit(
        self, customer_id: str, grant_id: str, *, options: Optional[RequestOptions] = None
    ) -> CreditGrant:
        """Void a credit grant — its remaining balance becomes unusable.

        Consumed credit is untouched.

        Raises:
            ConflictError: 409 ``CREDIT_GRANT_ALREADY_VOIDED``.
        """
        return self._client._request(
            "delete",
            f"/customers/{seg(customer_id)}/credit/{seg(grant_id)}",
            cast_to=CreditGrant,
            options=options,
        )


class AsyncCustomers(AsyncAPIResource):
    """Customers — the people and businesses you bill (async).

    ::

        customer = await nombaone.customers.create(
            email="ada@example.com", name="Ada Lovelace",
        )
    """

    async def create(
        self,
        *,
        email: str,
        name: str,
        phone: Union[str, NotGiven] = NOT_GIVEN,
        metadata: Union[Metadata, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Customer:
        """Create a customer. See :meth:`Customers.create` for parameters and errors.

        Example::

            customer = await nombaone.customers.create(
                email="ada@example.com", name="Ada Lovelace",
            )
        """
        return await self._client._request(
            "post",
            "/customers",
            cast_to=Customer,
            body={"email": email, "name": name, "phone": phone, "metadata": metadata},
            options=options,
        )

    async def retrieve(
        self, customer_id: str, *, options: Optional[RequestOptions] = None
    ) -> Customer:
        """Retrieve a customer by id. See :meth:`Customers.retrieve`."""
        return await self._client._request(
            "get", f"/customers/{seg(customer_id)}", cast_to=Customer, options=options
        )

    async def update(
        self,
        customer_id: str,
        *,
        name: Union[str, NotGiven] = NOT_GIVEN,
        phone: Union[str, None, NotGiven] = NOT_GIVEN,
        metadata: Union[Metadata, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> Customer:
        """Update a customer's mutable fields. See :meth:`Customers.update`.

        Pass ``phone=None`` to clear the number; omitting it leaves it untouched.
        """
        return await self._client._request(
            "patch",
            f"/customers/{seg(customer_id)}",
            cast_to=Customer,
            body={"name": name, "phone": phone, "metadata": metadata},
            options=options,
        )

    async def list(
        self,
        *,
        email: Union[str, NotGiven] = NOT_GIVEN,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        cursor: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> AsyncPage[Customer]:
        """List customers, newest first. See :meth:`Customers.list`.

        Example::

            async for customer in await nombaone.customers.list():
                print(customer.email)
        """
        return await self._client._request_page(
            "get",
            "/customers",
            item_cast=Customer,
            query={"email": email, "limit": limit, "cursor": cursor},
            options=options,
        )

    async def apply_discount(
        self, customer_id: str, *, coupon: str, options: Optional[RequestOptions] = None
    ) -> Discount:
        """Apply a coupon to a customer. See :meth:`Customers.apply_discount`."""
        return await self._client._request(
            "post",
            f"/customers/{seg(customer_id)}/discount",
            cast_to=Discount,
            body={"coupon": coupon},
            options=options,
        )

    async def remove_discount(
        self, customer_id: str, *, options: Optional[RequestOptions] = None
    ) -> Discount:
        """Remove the customer's active discount. See :meth:`Customers.remove_discount`."""
        return await self._client._request(
            "delete",
            f"/customers/{seg(customer_id)}/discount",
            cast_to=Discount,
            options=options,
        )

    async def grant_credit(
        self,
        customer_id: str,
        *,
        amount_in_kobo: Kobo,
        source: Union[str, NotGiven] = NOT_GIVEN,
        source_reference: Union[str, NotGiven] = NOT_GIVEN,
        metadata: Union[Metadata, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> CreditGrant:
        """Grant credit to a customer. See :meth:`Customers.grant_credit`.

        ``amount_in_kobo`` is **integer kobo** (``₦1.00 == 100``): ``250_000`` is
        ₦2,500, not ₦250,000.
        """
        return await self._client._request(
            "post",
            f"/customers/{seg(customer_id)}/credit",
            cast_to=CreditGrant,
            body={
                "amountInKobo": amount_in_kobo,
                "source": source,
                "sourceReference": source_reference,
                "metadata": metadata,
            },
            options=options,
        )

    async def retrieve_credit_balance(
        self, customer_id: str, *, options: Optional[RequestOptions] = None
    ) -> CreditBalance:
        """Retrieve the customer's credit balance. See :meth:`Customers.retrieve_credit_balance`."""
        return await self._client._request(
            "get",
            f"/customers/{seg(customer_id)}/credit",
            cast_to=CreditBalance,
            options=options,
        )

    async def void_credit(
        self, customer_id: str, grant_id: str, *, options: Optional[RequestOptions] = None
    ) -> CreditGrant:
        """Void a credit grant. See :meth:`Customers.void_credit`."""
        return await self._client._request(
            "delete",
            f"/customers/{seg(customer_id)}/credit/{seg(grant_id)}",
            cast_to=CreditGrant,
            options=options,
        )
