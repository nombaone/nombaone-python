"""Verify and parse NombaOne webhook deliveries.

Available as ``nombaone.webhooks`` on a client, or standalone via
``from nombaone import webhooks`` — verification needs only the endpoint's signing
secret, never an API key.

**Feed it the raw request body.** ``json.loads`` + re-serialization can reorder
keys and change bytes, which breaks the signature. Capture the body before any
framework parses it (Django ``request.body``, Flask ``request.get_data()``,
FastAPI ``await request.body()``).
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from typing import Optional, Union

from ._exceptions import WebhookVerificationError
from .webhook_events import WebhookEvent

__all__ = ["Webhooks", "webhooks"]

#: Default maximum age (seconds) between a delivery's ``t`` and now, either way.
DEFAULT_TOLERANCE_SECONDS = 300


def _to_bytes(payload: Union[str, bytes]) -> bytes:
    return payload if isinstance(payload, bytes) else payload.encode("utf-8")


def _compute_signature(secret: str, timestamp: str, body: bytes) -> str:
    message = f"{timestamp}.".encode() + body
    return hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()


def _parse_signature_header(header: str) -> tuple[str, list[str]]:
    timestamp: Optional[str] = None
    signatures: list[str] = []
    for pair in header.split(","):
        eq = pair.find("=")
        if eq == -1:
            continue
        key = pair[:eq].strip()
        value = pair[eq + 1 :].strip()
        if key == "t":
            timestamp = value
        # Multiple `v1` entries are legal during secret rotation — any match passes.
        elif key == "v1" and value:
            signatures.append(value)
    if timestamp is None or not signatures:
        raise WebhookVerificationError(
            'Malformed X-Nombaone-Signature header — expected "t=<unix>,v1=<hex>".'
        )
    return timestamp, signatures


class Webhooks:
    """Verify + parse incoming webhook deliveries (pure crypto, no API calls)."""

    def construct_event(
        self,
        payload: Union[str, bytes],
        signature_header: str,
        secret: str,
        *,
        tolerance: float = DEFAULT_TOLERANCE_SECONDS,
    ) -> WebhookEvent:
        """Verify a delivery's signature and timestamp, then parse the typed event.

        This is the one call your handler needs. Delivery is **at-least-once** —
        after verification, dedupe on ``event.event.id`` before acting.

        Args:
            payload: The exact raw request body (``str`` or ``bytes``).
            signature_header: The ``X-Nombaone-Signature`` header value.
            secret: The endpoint's signing secret (shown once at creation).
            tolerance: Max allowed timestamp age in seconds (default 300).

        Raises:
            WebhookVerificationError: On a missing/malformed header, a stale
                timestamp, an invalid signature, or a non-JSON body.

        Example (Flask)::

            @app.post("/nombaone/webhooks")
            def hook():
                event = webhooks.construct_event(
                    request.get_data(),  # the RAW body — never re-serialize
                    request.headers.get("x-nombaone-signature", ""),
                    os.environ["NOMBAONE_WEBHOOK_SECRET"],
                )
                if already_processed(event.event.id):
                    return "", 200
                if event.type == "invoice.paid":
                    unlock(event.data["reference"])
                return "", 200  # respond 2xx fast; do heavy work async
        """
        self.verify_signature(payload, signature_header, secret, tolerance=tolerance)

        raw_body = _to_bytes(payload).decode("utf-8")
        try:
            parsed = json.loads(raw_body)
        except ValueError as exc:
            raise WebhookVerificationError("Webhook payload was not valid JSON.") from exc
        if not isinstance(parsed, dict):
            raise WebhookVerificationError("Webhook payload was not a JSON object.")

        # Defensive: guarantee a dedupe-able `event.id` even if a delivery body
        # arrives flat (older shape) — fall back to top-level fields.
        event = parsed.get("event")
        if not isinstance(event, dict):
            parsed["event"] = {
                "id": parsed.get("id", "") if isinstance(parsed.get("id"), str) else "",
                "type": parsed.get("type", "") if isinstance(parsed.get("type"), str) else "",
                "createdAt": parsed.get("createdAt", "")
                if isinstance(parsed.get("createdAt"), str)
                else "",
            }
        return WebhookEvent.model_validate(parsed)

    def verify_signature(
        self,
        payload: Union[str, bytes],
        signature_header: str,
        secret: str,
        *,
        tolerance: float = DEFAULT_TOLERANCE_SECONDS,
    ) -> None:
        """Verify only (no parse).

        Raises :class:`~nombaone.WebhookVerificationError` with a distinct message per
        failure mode; returns ``None`` on success.
        """
        if not signature_header:
            raise WebhookVerificationError(
                "Missing X-Nombaone-Signature header — is this request really from NombaOne?"
            )
        if not secret:
            raise WebhookVerificationError(
                "Missing signing secret — pass the secret shown when the endpoint was created."
            )

        timestamp, signatures = _parse_signature_header(signature_header)

        try:
            timestamp_seconds = float(timestamp)
        except ValueError as exc:
            raise WebhookVerificationError(
                "Malformed X-Nombaone-Signature header — `t` is not a unix timestamp."
            ) from exc

        age = abs(time.time() - timestamp_seconds)
        if age > tolerance:
            raise WebhookVerificationError(
                f"Webhook timestamp is outside the allowed tolerance ({round(age)}s old, "
                f"limit {round(tolerance)}s) — possible replay, or severe clock skew."
            )

        expected = _compute_signature(secret, timestamp, _to_bytes(payload))
        matched = any(hmac.compare_digest(candidate, expected) for candidate in signatures)
        if not matched:
            raise WebhookVerificationError(
                "Webhook signature verification failed — check you are using this endpoint's "
                "current signing secret and the exact raw request body (no re-serialization)."
            )

    def generate_test_header(
        self,
        payload: Union[str, bytes],
        secret: str,
        *,
        timestamp: Optional[int] = None,
    ) -> str:
        """Build a valid ``X-Nombaone-Signature`` header for a payload.

        For testing your own handler without waiting on a real delivery.

        Example::

            payload = json.dumps({"id": "nbo…whd", "type": "invoice.paid", "event": {...}, "data": {}})
            header = webhooks.generate_test_header(payload, "nbo_whsec_test")
            event = webhooks.construct_event(payload, header, "nbo_whsec_test")
        """
        ts = str(timestamp if timestamp is not None else int(time.time()))
        return f"t={ts},v1={_compute_signature(secret, ts, _to_bytes(payload))}"


#: Standalone helper — verify deliveries without constructing a client.
webhooks = Webhooks()
