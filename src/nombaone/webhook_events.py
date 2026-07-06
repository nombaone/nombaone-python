"""The typed outbound event catalog.

A verified webhook delivery is parsed into a :class:`WebhookEvent`. Branch on
``event.type`` (a plain string, so unknown future types still parse) and read the
per-type keys from ``event.data``. :data:`WEBHOOK_EVENT_TYPES` lists every type
the platform emits today.

**Dedupe on ``event.event.id``** — delivery is at-least-once, and replays keep
that id stable.
"""

from __future__ import annotations

from ._models import Metadata, NombaModel

__all__ = ["WebhookEvent", "WebhookEventInfo", "WEBHOOK_EVENT_TYPES"]


class WebhookEventInfo(NombaModel):
    """The underlying domain event carried by a delivery."""

    #: ``nbo…evt`` — the id webhook receivers dedupe on.
    id: str
    #: Catalog event type, e.g. ``invoice.paid``.
    type: str
    created_at: str


class WebhookEvent(NombaModel):
    """A verified, parsed webhook delivery.

    ``type`` is the event type (open — an event added by the API tomorrow still
    parses). ``data`` carries the per-type payload; look up its keys directly::

        event = nombaone.webhooks.construct_event(raw_body, header, secret)
        if already_processed(event.event.id):        # at-least-once ⇒ dedupe
            return
        if event.type == "invoice.paid":
            unlock(event.data["reference"])
        elif event.type == "invoice.payment_failed":
            note(event.data["reason"])
        elif event.type == "invoice.action_required":
            email(customer, event.data["checkoutLink"])
    """

    #: The delivery reference (``nbo…whd``) — unique per delivery attempt-target.
    id: str
    #: The event type, e.g. ``invoice.paid``.
    type: str
    #: The underlying domain event. **Dedupe on ``event.id``.**
    event: WebhookEventInfo
    #: The per-type payload. Always carries a ``reference`` to the affected resource.
    data: Metadata = {}


#: Every event type the platform can deliver today (the catalog is kept open —
#: an unknown type still parses into a :class:`WebhookEvent`).
WEBHOOK_EVENT_TYPES = (
    "customer.created",
    "customer.updated",
    "coupon.created",
    "discount.created",
    "discount.removed",
    "plan.created",
    "plan.updated",
    "plan.archived",
    "price.created",
    "price.deactivated",
    "subscription.created",
    "subscription.updated",
    "subscription.trial_will_end",
    "subscription.activated",
    "subscription.paused",
    "subscription.resumed",
    "subscription.canceled",
    "subscription.churned",
    "invoice.created",
    "invoice.finalized",
    "invoice.paid",
    "invoice.payment_failed",
    "invoice.payment_partially_collected",
    "invoice.payment_recovered",
    "invoice.action_required",
    "invoice.voided",
    "payment_method.attached",
    "payment_method.updated",
    "payment_method.expiring",
    "settlement.created",
    "settlement.refunded",
    "settlement.payout_created",
)
