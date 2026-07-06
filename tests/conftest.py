"""Shared fixtures.

``no_sleep`` neutralizes real backoff waits so retry tests run instantly while
still recording the delays the transport asked for (used to assert that
``Retry-After`` is honored).
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest


@pytest.fixture
def sleeps(monkeypatch: pytest.MonkeyPatch) -> Iterator[list[float]]:
    """Record and swallow every backoff sleep (sync and async)."""
    recorded: list[float] = []

    def fake_sync_sleep(seconds: float) -> None:
        recorded.append(seconds)

    async def fake_async_sleep(seconds: float) -> None:
        recorded.append(seconds)

    monkeypatch.setattr("nombaone._client.time.sleep", fake_sync_sleep)
    monkeypatch.setattr("nombaone._client.asyncio.sleep", fake_async_sleep)
    yield recorded
