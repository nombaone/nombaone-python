"""Webhook receiver: verify the signature, dedupe, and dispatch.

This script is self-contained — it signs a sample delivery with
``generate_test_header`` and runs it through ``construct_event``, so you can see
the verify → dedupe → handle flow without standing up a server:

    python examples/04_webhook_receiver.py

Verification needs only the signing secret (no API key). In a real app, capture
the RAW request body — never a re-serialized one — and pass it straight in. The
framework snippets at the bottom show how.
"""

import json

from nombaone import webhooks

SIGNING_SECRET = "nbo_whsec_example_0123456789abcdef0123456789abcdef"

# What NombaOne POSTs to your endpoint (shape only; yours arrives over HTTP).
raw_body = json.dumps(
    {
        "id": "nbo000000000001whd",
        "type": "invoice.paid",
        "event": {
            "id": "nbo000000000001evt",
            "type": "invoice.paid",
            "createdAt": "2026-07-05T10:00:00.000Z",
        },
        "data": {"reference": "nbo000000000001inv"},
    }
)
signature_header = webhooks.generate_test_header(raw_body, SIGNING_SECRET)

_seen: set[str] = set()


def handle_delivery(raw: str, header: str) -> None:
    # Raises WebhookVerificationError on a bad signature, stale timestamp, etc.
    event = webhooks.construct_event(raw, header, SIGNING_SECRET)

    # Delivery is at-least-once — dedupe on the event id before doing any work.
    if event.event.id in _seen:
        print(f"duplicate {event.event.id} — already handled")
        return
    _seen.add(event.event.id)

    if event.type == "invoice.paid":
        print(f"✓ invoice paid: unlock access for {event.data['reference']}")
    elif event.type == "invoice.payment_failed":
        print(f"! payment failed: {event.data.get('reason')}")
    elif event.type == "invoice.action_required":
        print(f"→ send the customer to {event.data['checkoutLink']}")
    else:
        print(f"(ignored {event.type})")


handle_delivery(raw_body, signature_header)
handle_delivery(raw_body, signature_header)  # second delivery is deduped

# --- In a real app -------------------------------------------------------- #
#
# Flask:
#   @app.post("/nombaone/webhooks")
#   def hook():
#       event = webhooks.construct_event(
#           request.get_data(),                              # RAW body
#           request.headers.get("x-nombaone-signature", ""),
#           os.environ["NOMBAONE_WEBHOOK_SECRET"],
#       )
#       ...
#       return "", 200
#
# FastAPI:
#   @app.post("/nombaone/webhooks")
#   async def hook(request: Request):
#       event = webhooks.construct_event(
#           await request.body(),                            # RAW body
#           request.headers.get("x-nombaone-signature", ""),
#           os.environ["NOMBAONE_WEBHOOK_SECRET"],
#       )
#       ...
#       return Response(status_code=200)
#
# Django:
#   event = webhooks.construct_event(
#       request.body,                                        # RAW body (bytes)
#       request.headers.get("x-nombaone-signature", ""),
#       os.environ["NOMBAONE_WEBHOOK_SECRET"],
#   )
