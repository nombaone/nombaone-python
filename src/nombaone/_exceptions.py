"""Errors are a feature.

Every failed API call raises a typed exception carrying the machine-readable
``code``, the human ``message``, an actionable ``hint`` telling you exactly what
to do next, and a ``doc_url`` deep-linking into the error reference — straight
off the wire, so the fix arrives with the failure.

Branch on ``err.code`` (stable) or ``isinstance`` (by HTTP class), never on the
message text (it may be reworded).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Optional

from ._constants import DEFAULT_ERROR_CODE_BY_STATUS, FALLBACK_ERROR_CODE

if TYPE_CHECKING:
    import httpx


class NombaoneError(Exception):
    """Base class for everything this SDK raises.

    Catch this to handle any SDK failure — API errors, connection problems,
    webhook verification failures, and client misconfiguration all derive from
    it::

        from nombaone import NombaoneError

        try:
            nombaone.subscriptions.create(customer_id=cid, price_id=pid)
        except NombaoneError as err:
            log.error("nombaone call failed: %s", err)
    """


class APIError(NombaoneError):
    """A non-2xx response from the API.

    Carries everything the error envelope said: the stable :attr:`code` to
    branch on, the :attr:`hint` telling you how to fix it, the :attr:`doc_url`
    into the error reference, per-field validation errors on 422s
    (:attr:`fields`), and the :attr:`request_id` to quote to support.

    Subclasses are keyed by HTTP status so ``isinstance`` reads naturally:
    :class:`AuthenticationError`, :class:`RateLimitError`,
    :class:`ValidationError`, and so on.
    """

    #: HTTP status of the response.
    status_code: int
    #: Stable machine-readable error code — branch on this. One of the platform's
    #: public codes (see :data:`nombaone.PUBLIC_ERROR_CODES`), but typed ``str`` so
    #: an unknown future code never breaks parsing.
    code: str
    #: Actionable guidance from the API on exactly what to do next.
    hint: str
    #: Deep link to this code's entry in the public error reference.
    doc_url: str
    #: Per-field validation errors (field path -> messages), present on 422s.
    fields: Optional[dict[str, list[str]]]
    #: The request id — include it when contacting support.
    request_id: Optional[str]

    def __init__(
        self,
        message: str,
        *,
        status_code: int,
        code: str,
        hint: str = "",
        doc_url: str = "",
        fields: Optional[dict[str, list[str]]] = None,
        request_id: Optional[str] = None,
    ) -> None:
        # Surface the hint in the raised message itself — the fix should arrive
        # with the failure, without a docs tab.
        super().__init__(f"{message} — {hint}" if hint else message)
        self.status_code = status_code
        self.code = code
        self.hint = hint
        self.doc_url = doc_url
        self.fields = fields
        self.request_id = request_id

    @classmethod
    def from_response(
        cls,
        status_code: int,
        body: Any,
        headers: Mapping[str, str] | httpx.Headers,
    ) -> APIError:
        """Build the right :class:`APIError` subclass from a response body.

        Degrades gracefully when the body is not a NombaOne error envelope (a
        proxy's HTML 502 page, say): the code falls back to the status default
        and parsing never raises.
        """
        parsed = _error_fields_from_body(body)
        code = parsed.get("code") or DEFAULT_ERROR_CODE_BY_STATUS.get(
            status_code, FALLBACK_ERROR_CODE
        )
        message = parsed.get("message") or f"Request failed with status {status_code}"
        request_id = parsed.get("request_id") or _header(headers, "x-request-id")

        details: dict[str, Any] = {
            "status_code": status_code,
            "code": code,
            "hint": parsed.get("hint", ""),
            "doc_url": parsed.get("doc_url", ""),
            "request_id": request_id,
        }
        if parsed.get("fields") is not None:
            details["fields"] = parsed["fields"]

        if status_code == 400:
            return BadRequestError(message, **details)
        if status_code == 401:
            return AuthenticationError(message, **details)
        if status_code == 403:
            return PermissionDeniedError(message, **details)
        if status_code == 404:
            return NotFoundError(message, **details)
        if status_code == 409:
            return ConflictError(message, **details)
        if status_code == 422:
            return ValidationError(message, **details)
        if status_code == 429:
            return RateLimitError(
                message,
                retry_after=_float_header(headers, "retry-after"),
                limit=_int_header(headers, "x-ratelimit-limit"),
                remaining=_int_header(headers, "x-ratelimit-remaining"),
                **details,
            )
        if status_code >= 500:
            return ServerError(message, **details)
        return cls(message, **details)


class BadRequestError(APIError):
    """400 — the request could not be understood."""


class AuthenticationError(APIError):
    """401 — missing, invalid, revoked, or wrong-environment API key."""


class PermissionDeniedError(APIError):
    """403 — valid key, but not allowed (missing scope, foreign resource)."""


class NotFoundError(APIError):
    """404 — no resource at that id in this environment."""


class ConflictError(APIError):
    """409 — conflicts with current state (including idempotency in-progress/reuse)."""


class ValidationError(APIError):
    """422 — one or more fields invalid; see :attr:`APIError.fields`."""


class RateLimitError(APIError):
    """429 — slow down; retry after :attr:`retry_after` seconds."""

    #: Seconds until the current rate-limit window rolls over (``Retry-After``).
    retry_after: Optional[float]
    #: Your per-window request cap (``X-RateLimit-Limit``).
    limit: Optional[int]
    #: Requests remaining in the current window (``X-RateLimit-Remaining``).
    remaining: Optional[int]

    def __init__(
        self,
        message: str,
        *,
        retry_after: Optional[float] = None,
        limit: Optional[int] = None,
        remaining: Optional[int] = None,
        **details: Any,
    ) -> None:
        super().__init__(message, **details)
        self.retry_after = retry_after
        self.limit = limit
        self.remaining = remaining


class ServerError(APIError):
    """5xx — something failed on NombaOne's side; safe to retry (the SDK already did)."""


class APIConnectionError(NombaoneError):
    """The request never completed — DNS, connection reset, or transport failure.

    Named ``APIConnectionError`` (not ``ConnectionError``) so it does not shadow
    the Python builtin.
    """


class APITimeoutError(APIConnectionError):
    """A single attempt exceeded its timeout budget. Retried automatically."""


class WebhookVerificationError(NombaoneError):
    """Webhook signature/timestamp verification failed. Reject the delivery."""


# --------------------------------------------------------------------------- #
# Body / header extraction helpers
# --------------------------------------------------------------------------- #


def _error_fields_from_body(body: Any) -> dict[str, Any]:
    """Pull the error fields out of a response body, tolerating any shape."""
    out: dict[str, Any] = {}
    if not isinstance(body, dict):
        return out
    error = body.get("error")
    if isinstance(error, dict):
        if isinstance(error.get("code"), str):
            out["code"] = error["code"]
        if isinstance(error.get("message"), str):
            out["message"] = error["message"]
        if isinstance(error.get("hint"), str):
            out["hint"] = error["hint"]
        if isinstance(error.get("docUrl"), str):
            out["doc_url"] = error["docUrl"]
        fields = error.get("fields")
        if isinstance(fields, dict):
            out["fields"] = fields
    meta = body.get("meta")
    if isinstance(meta, dict) and isinstance(meta.get("requestId"), str):
        out["request_id"] = meta["requestId"]
    return out


def _header(headers: Mapping[str, str] | httpx.Headers, name: str) -> Optional[str]:
    try:
        value = headers.get(name)
    except Exception:
        return None
    return value if isinstance(value, str) else None


def _float_header(headers: Mapping[str, str] | httpx.Headers, name: str) -> Optional[float]:
    raw = _header(headers, name)
    if raw is None:
        return None
    try:
        return float(raw)
    except ValueError:
        return None


def _int_header(headers: Mapping[str, str] | httpx.Headers, name: str) -> Optional[int]:
    raw = _header(headers, name)
    if raw is None:
        return None
    try:
        return int(raw)
    except ValueError:
        return None
