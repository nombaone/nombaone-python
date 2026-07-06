"""Webhook verification: golden vectors + the full rejection matrix (§6)."""

from __future__ import annotations

import json
import time

import pytest

from nombaone import WebhookEvent, WebhookVerificationError, webhooks

# The golden vector — must pass byte-for-byte across every SDK.
GOLDEN_SECRET = "nbo_whsec_golden_0123456789abcdef0123456789abcdef"
GOLDEN_T = 1751600000
GOLDEN_PAYLOAD = (
    '{"id":"nbo000000000001whd","type":"invoice.paid",'
    '"event":{"id":"nbo000000000001evt","type":"invoice.paid",'
    '"createdAt":"2026-07-04T10:00:00.000Z"},'
    '"data":{"reference":"nbo000000000001inv"}}'
)
GOLDEN_HEADER = "t=1751600000,v1=ba56a072beccddbc014a3f72ef1b4a30e2008b61dcbcca4ae2f16c7e4427b374"

# `t` is fixed in the past, so verify golden cases with an effectively-infinite
# tolerance; timestamp-window behavior is tested separately with fresh stamps.
HUGE = 10**12


def test_golden_vector_constructs_typed_event() -> None:
    event = webhooks.construct_event(GOLDEN_PAYLOAD, GOLDEN_HEADER, GOLDEN_SECRET, tolerance=HUGE)
    assert isinstance(event, WebhookEvent)
    assert event.type == "invoice.paid"
    assert event.event.id == "nbo000000000001evt"  # the dedupe key
    assert event.data["reference"] == "nbo000000000001inv"


def test_golden_vector_verifies_with_bytes_payload() -> None:
    # The raw body may arrive as bytes; verification must be byte-identical.
    webhooks.verify_signature(
        GOLDEN_PAYLOAD.encode("utf-8"), GOLDEN_HEADER, GOLDEN_SECRET, tolerance=HUGE
    )


def test_tampered_payload_is_rejected() -> None:
    tampered = GOLDEN_PAYLOAD.replace("nbo000000000001inv", "nbo000000000009inv")
    with pytest.raises(WebhookVerificationError, match="signature verification failed"):
        webhooks.construct_event(tampered, GOLDEN_HEADER, GOLDEN_SECRET, tolerance=HUGE)


def test_wrong_secret_is_rejected() -> None:
    with pytest.raises(WebhookVerificationError, match="signature verification failed"):
        webhooks.construct_event(GOLDEN_PAYLOAD, GOLDEN_HEADER, "nbo_whsec_wrong", tolerance=HUGE)


def test_stale_timestamp_is_rejected_at_default_tolerance() -> None:
    stale = int(time.time()) - 301
    header = webhooks.generate_test_header(GOLDEN_PAYLOAD, GOLDEN_SECRET, timestamp=stale)
    with pytest.raises(WebhookVerificationError, match="outside the allowed tolerance"):
        webhooks.verify_signature(GOLDEN_PAYLOAD, header, GOLDEN_SECRET)


def test_future_timestamp_is_rejected_symmetrically() -> None:
    future = int(time.time()) + 301
    header = webhooks.generate_test_header(GOLDEN_PAYLOAD, GOLDEN_SECRET, timestamp=future)
    with pytest.raises(WebhookVerificationError, match="outside the allowed tolerance"):
        webhooks.verify_signature(GOLDEN_PAYLOAD, header, GOLDEN_SECRET)


def test_fresh_timestamp_within_tolerance_passes() -> None:
    header = webhooks.generate_test_header(GOLDEN_PAYLOAD, GOLDEN_SECRET)
    webhooks.verify_signature(GOLDEN_PAYLOAD, header, GOLDEN_SECRET)  # no raise


def test_multiple_v1_where_only_the_second_matches_is_accepted() -> None:
    # Secret rotation: the header may carry several v1= pairs; any match passes.
    good = webhooks.generate_test_header(GOLDEN_PAYLOAD, GOLDEN_SECRET, timestamp=GOLDEN_T)
    good_sig = good.split("v1=")[1]
    header = f"t={GOLDEN_T},v1=deadbeef,v1={good_sig}"
    event = webhooks.construct_event(GOLDEN_PAYLOAD, header, GOLDEN_SECRET, tolerance=HUGE)
    assert event.type == "invoice.paid"


def test_missing_header_has_distinct_message() -> None:
    with pytest.raises(WebhookVerificationError, match="Missing X-Nombaone-Signature"):
        webhooks.verify_signature(GOLDEN_PAYLOAD, "", GOLDEN_SECRET)


def test_missing_secret_has_distinct_message() -> None:
    with pytest.raises(WebhookVerificationError, match="Missing signing secret"):
        webhooks.verify_signature(GOLDEN_PAYLOAD, GOLDEN_HEADER, "")


def test_malformed_header_is_rejected() -> None:
    with pytest.raises(WebhookVerificationError, match="Malformed"):
        webhooks.verify_signature(GOLDEN_PAYLOAD, "not-a-signature-header", GOLDEN_SECRET)


def test_non_unix_timestamp_is_rejected() -> None:
    with pytest.raises(WebhookVerificationError, match="not a unix timestamp"):
        webhooks.verify_signature(GOLDEN_PAYLOAD, "t=abc,v1=deadbeef", GOLDEN_SECRET)


def test_non_json_body_after_valid_signature_raises() -> None:
    body = "this is not json"
    header = webhooks.generate_test_header(body, GOLDEN_SECRET)
    with pytest.raises(WebhookVerificationError, match="not valid JSON"):
        webhooks.construct_event(body, header, GOLDEN_SECRET)


def test_flat_legacy_body_synthesizes_event_for_dedupe() -> None:
    # Older/flat delivery shape (top-level id/type/createdAt, no nested `event`).
    flat = json.dumps(
        {
            "id": "nbo000000000002whd",
            "type": "invoice.paid",
            "createdAt": "2026-07-05T10:00:00.000Z",
            "data": {"reference": "nbo000000000002inv"},
        }
    )
    header = webhooks.generate_test_header(flat, GOLDEN_SECRET)
    event = webhooks.construct_event(flat, header, GOLDEN_SECRET)
    # `event.event.id` still works as a dedupe key.
    assert event.event.id == "nbo000000000002whd"
    assert event.event.type == "invoice.paid"


def test_generate_test_header_round_trips() -> None:
    payload = json.dumps(
        {
            "id": "nbo000000000003whd",
            "type": "customer.created",
            "event": {
                "id": "nbo000000000003evt",
                "type": "customer.created",
                "createdAt": "2026-07-05T10:00:00.000Z",
            },
            "data": {"reference": "nbo000000000003cus"},
        }
    )
    header = webhooks.generate_test_header(payload, "nbo_whsec_test")
    event = webhooks.construct_event(payload, header, "nbo_whsec_test")
    assert event.type == "customer.created"
