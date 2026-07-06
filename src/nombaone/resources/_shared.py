"""Objects that appear across several resource namespaces.

Everything here mirrors the API's response DTOs field-for-field. Wire fields are
camelCase; attributes are snake_case.
"""

from __future__ import annotations

from typing import Optional

from .._models import Kobo, Metadata, Mode, NombaModel


class Discount(NombaModel):
    """A coupon applied to a customer or subscription (the *application*, not the coupon)."""

    #: Always ``"discount"``.
    domain: str
    #: ``nbo…dsc``
    id: str
    coupon_id: str
    customer_id: Optional[str] = None
    subscription_id: Optional[str] = None
    #: ``active`` | ``ended``
    status: str
    #: Cycles left for ``repeating`` coupons; ``None`` for ``once`` / ``forever``.
    cycles_remaining: Optional[int] = None
    start_at: str
    end_at: Optional[str] = None
    mode: Mode
    created_at: str


class DomainEvent(NombaModel):
    """An entry in the append-only domain-event log — the audit trail behind every webhook."""

    #: Always ``"event"``.
    domain: str
    #: ``nbo…evt`` — the id webhook receivers dedupe on.
    id: str
    #: Catalog event type, e.g. ``invoice.paid``.
    type: str
    payload: Metadata = {}
    created_at: str


class InvoiceLineItem(NombaModel):
    """One line on an invoice. Amounts are integer kobo; discounts/credits are negative."""

    id: str
    #: ``subscription`` | ``proration`` | ``discount`` | ``credit`` | ``adjustment``
    kind: str
    description: str
    #: Integer kobo (``₦1.00 == 100``). Negative for discount/credit lines.
    amount_in_kobo: Kobo
    quantity: int


__all__ = ["Discount", "DomainEvent", "InvoiceLineItem"]
