"""Small pure helpers shared across the transport and resources.

Kept free of I/O so they are trivially unit-testable and identical for the sync
and async paths.
"""

from __future__ import annotations

import email.utils
import random
import uuid
from collections.abc import Mapping
from typing import Any, Optional
from urllib.parse import quote

from ._constants import BASE_BACKOFF_SECONDS, MAX_BACKOFF_SECONDS
from ._models import is_given


def generate_idempotency_key() -> str:
    """A fresh UUIDv4 for one logical POST, reused across its automatic retries."""
    return str(uuid.uuid4())


def full_jitter_backoff(attempt: int) -> float:
    """Full-jitter exponential backoff, in seconds.

    A uniform random delay in ``[0, min(8s, 0.5s · 2**attempt))``. Jitter keeps
    a fleet of retrying clients from stampeding the API in lockstep.
    """
    # `2.0 ** attempt` (float base) keeps the result strictly ``float`` — an int
    # base makes the exponent's type ``Any`` (negative powers return floats).
    ceiling = min(MAX_BACKOFF_SECONDS, BASE_BACKOFF_SECONDS * (2.0**attempt))
    return random.random() * ceiling


def parse_retry_after(headers: Mapping[str, str]) -> Optional[float]:
    """Parse a ``Retry-After`` header into seconds.

    Accepts delta-seconds or an HTTP-date; returns ``None`` when the header is
    absent or unparseable so the caller falls back to its own backoff.
    """
    raw = headers.get("retry-after") if hasattr(headers, "get") else None
    if raw is None:
        return None
    raw = raw.strip()
    try:
        seconds = float(raw)
        return seconds if seconds >= 0 else None
    except ValueError:
        pass
    # HTTP-date form. `parsedate_to_datetime` raises on Python 3.10+ and returns
    # None on 3.9 for a malformed value — a bare `None` there would then raise
    # AttributeError. Treat every failure mode as "unparseable → fall back".
    import datetime as _dt

    try:
        parsed = email.utils.parsedate_to_datetime(raw)
        now = _dt.datetime.now(tz=parsed.tzinfo or _dt.timezone.utc)
        return max(0.0, (parsed - now).total_seconds())
    except (TypeError, ValueError, AttributeError):
        return None


def merge_headers(
    *layers: Optional[Mapping[str, Optional[str]]],
) -> dict[str, str]:
    """Merge header layers left-to-right.

    Later layers win; a ``None`` value deletes the header entirely (letting a
    caller strip an SDK default for one request). Names are lowercased once —
    HTTP headers are case-insensitive.
    """
    out: dict[str, str] = {}
    for layer in layers:
        if not layer:
            continue
        for name, value in layer.items():
            key = name.lower()
            if value is None:
                out.pop(key, None)
            else:
                out[key] = value
    return out


def build_body(mapping: Mapping[str, Any]) -> dict[str, Any]:
    """Assemble a JSON request body, dropping only :data:`NOT_GIVEN` values.

    An explicit ``None`` is **kept** — it is how nullable fields are cleared.
    Keys must already be the exact camelCase wire names.
    """
    return {key: value for key, value in mapping.items() if is_given(value)}


def build_query(mapping: Optional[Mapping[str, Any]]) -> dict[str, Any]:
    """Assemble query parameters, dropping both :data:`NOT_GIVEN` and ``None``.

    Unset filters are omitted entirely rather than sent empty. Primitives (bool,
    int, str) are left for httpx to serialize. Keys must already be the exact
    camelCase wire names.
    """
    if not mapping:
        return {}
    return {key: value for key, value in mapping.items() if is_given(value) and value is not None}


def seg(value: Any) -> str:
    """URL-encode a single path segment (ids are opaque; never trust their shape)."""
    return quote(str(value), safe="")
