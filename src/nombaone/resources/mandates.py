"""Mandates — direct-debit (NIBSS) authorizations. Asynchronous by nature."""

from __future__ import annotations

from typing import Any, Optional, Union

from .._models import NOT_GIVEN, Kobo, NombaModel, NotGiven, RequestOptions
from .._utils import seg
from ._base import AsyncAPIResource, SyncAPIResource
from .payment_methods import PaymentMethod

__all__ = ["MandateSetup", "Mandates", "AsyncMandates"]


class MandateSetup(NombaModel):
    """What mandate creation hands back — consent is still pending at this point."""

    #: Always ``"mandate_setup"``.
    domain: str
    #: The payment-method reference this mandate will live under (``nbo…pmt``).
    reference: str
    #: The provider-side mandate reference.
    mandate_ref: str
    #: ``consent_pending`` until the customer's bank confirms.
    status: str
    #: Human instructions to relay to the customer to authorize the debit.
    consent_instruction: str


def _mandate_body(
    customer_ref: str,
    customer_account_number: str,
    bank_code: str,
    customer_name: str,
    customer_account_name: str,
    customer_phone_number: str,
    customer_address: str,
    narration: str,
    max_amount_in_kobo: Kobo,
    frequency: Union[str, NotGiven],
    start_date: Union[str, NotGiven],
    end_date: Union[str, NotGiven],
) -> dict[str, Any]:
    return {
        "customerRef": customer_ref,
        "customerAccountNumber": customer_account_number,
        "bankCode": bank_code,
        "customerName": customer_name,
        "customerAccountName": customer_account_name,
        "customerPhoneNumber": customer_phone_number,
        "customerAddress": customer_address,
        "narration": narration,
        "maxAmountInKobo": max_amount_in_kobo,
        "frequency": frequency,
        "startDate": start_date,
        "endDate": end_date,
    }


class Mandates(SyncAPIResource):
    """Direct-debit mandates (NIBSS).

    Creation is **asynchronous**: the mandate starts ``consent_pending`` and
    activates only after the customer authorizes it with their bank — the engine
    sweeps for activation and fires ``payment_method.attached`` /
    ``payment_method.updated``. Don't poll; listen for the webhook, and don't
    charge before it's active (``MANDATE_NOT_ACTIVE`` / ``MANDATE_CONSENT_PENDING``).
    """

    def create(
        self,
        *,
        customer_ref: str,
        customer_account_number: str,
        bank_code: str,
        customer_name: str,
        customer_account_name: str,
        customer_phone_number: str,
        customer_address: str,
        narration: str,
        max_amount_in_kobo: Kobo,
        frequency: Union[str, NotGiven] = NOT_GIVEN,
        start_date: Union[str, NotGiven] = NOT_GIVEN,
        end_date: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> MandateSetup:
        """Create a mandate. The SDK sends an ``Idempotency-Key`` automatically.

        Args:
            bank_code: CBN 3-digit bank code (058 GTB · 044 Access · 033 UBA · …).
            max_amount_in_kobo: Hard per-debit ceiling, **integer kobo**
                (``₦1.00 == 100``). Charges above it fail with
                ``MANDATE_MAX_AMOUNT_EXCEEDED``.
            frequency: ``variable`` | ``weekly`` | ``every_two_weeks`` | ``monthly``
                (default) | ``every_two_months`` | ``every_three_months`` |
                ``every_four_months`` | ``every_six_months`` | ``every_twelve_months``.

        Relay ``mandate.consent_instruction`` to the customer, then wait for the
        webhook — do not charge before the mandate is active.

        Example::

            mandate = nombaone.mandates.create(
                customer_ref=customer.id, customer_account_number="0123456789",
                bank_code="058", customer_name="Ada Lovelace",
                customer_account_name="Ada Lovelace", customer_phone_number="+2348012345678",
                customer_address="1 Marina, Lagos", narration="Acme Pro subscription",
                max_amount_in_kobo=500_000,
            )
        """
        return self._client._request(
            "post",
            "/mandates",
            cast_to=MandateSetup,
            body=_mandate_body(
                customer_ref,
                customer_account_number,
                bank_code,
                customer_name,
                customer_account_name,
                customer_phone_number,
                customer_address,
                narration,
                max_amount_in_kobo,
                frequency,
                start_date,
                end_date,
            ),
            options=options,
        )

    def retrieve(
        self, mandate_id: str, *, options: Optional[RequestOptions] = None
    ) -> PaymentMethod:
        """Check a mandate's current standing.

        Returns the underlying **payment-method** row (its ``status`` moves
        ``consent_pending`` → ``active``), not a mandate object.
        """
        return self._client._request(
            "get", f"/mandates/{seg(mandate_id)}", cast_to=PaymentMethod, options=options
        )


class AsyncMandates(AsyncAPIResource):
    """Direct-debit mandates (NIBSS) — asynchronous consent (async)."""

    async def create(
        self,
        *,
        customer_ref: str,
        customer_account_number: str,
        bank_code: str,
        customer_name: str,
        customer_account_name: str,
        customer_phone_number: str,
        customer_address: str,
        narration: str,
        max_amount_in_kobo: Kobo,
        frequency: Union[str, NotGiven] = NOT_GIVEN,
        start_date: Union[str, NotGiven] = NOT_GIVEN,
        end_date: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> MandateSetup:
        """Create a mandate. See :meth:`Mandates.create`.

        ``max_amount_in_kobo`` is **integer kobo** (``₦1.00 == 100``).
        """
        return await self._client._request(
            "post",
            "/mandates",
            cast_to=MandateSetup,
            body=_mandate_body(
                customer_ref,
                customer_account_number,
                bank_code,
                customer_name,
                customer_account_name,
                customer_phone_number,
                customer_address,
                narration,
                max_amount_in_kobo,
                frequency,
                start_date,
                end_date,
            ),
            options=options,
        )

    async def retrieve(
        self, mandate_id: str, *, options: Optional[RequestOptions] = None
    ) -> PaymentMethod:
        """Check a mandate's standing (returns a PaymentMethod). See :meth:`Mandates.retrieve`."""
        return await self._client._request(
            "get", f"/mandates/{seg(mandate_id)}", cast_to=PaymentMethod, options=options
        )
