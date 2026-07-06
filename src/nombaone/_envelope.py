"""Response-envelope parsing.

Every endpoint wraps its payload in the same envelope::

    { "success": true, "statusCode": 200, "data": …, "meta": { "requestId": … } }

List endpoints add a **top-level** ``pagination`` block (not nested in ``meta``).
The SDK unwraps ``data`` as the return value and surfaces ``requestId`` and (for
lists) ``pagination`` alongside it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Optional

if TYPE_CHECKING:
    import httpx


@dataclass(frozen=True)
class ParsedEnvelope:
    """The pieces pulled out of a success envelope."""

    data: Any
    request_id: Optional[str]
    pagination: Optional[dict[str, Any]]


def parse_success_envelope(
    body: Any,
    headers: httpx.Headers,
) -> Optional[ParsedEnvelope]:
    """Extract ``data`` / ``requestId`` / ``pagination`` from a 2xx body.

    Returns ``None`` when the body is not a recognizable envelope, so the caller
    can raise a clear error rather than hand back garbage.
    """
    if not isinstance(body, dict) or "data" not in body:
        return None

    meta = body.get("meta")
    request_id = meta.get("requestId") if isinstance(meta, dict) else None
    if not isinstance(request_id, str):
        request_id = headers.get("x-request-id")

    pagination = body.get("pagination")
    if not isinstance(pagination, dict):
        pagination = None

    return ParsedEnvelope(data=body["data"], request_id=request_id, pagination=pagination)
