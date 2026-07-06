"""Base classes for resource namespaces.

A resource is a thin binding of method names to HTTP calls: it holds a reference
to the client and forwards to ``client._request`` / ``client._request_page``.
The sync and async bases are separate so the twin classes get correctly-typed
clients.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .._client import AsyncNombaone, Nombaone


class SyncAPIResource:
    """Base for every synchronous resource namespace."""

    def __init__(self, client: Nombaone) -> None:
        self._client = client


class AsyncAPIResource:
    """Base for every asynchronous resource namespace."""

    def __init__(self, client: AsyncNombaone) -> None:
        self._client = client
