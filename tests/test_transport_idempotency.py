"""The money-safety invariant: idempotency keys computed once, reused on retry.

Every test runs against both the sync and the async client.
"""

from __future__ import annotations

import re

import pytest

from nombaone import RequestOptions

from .helpers import MockAPI, do_request, make_client

UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")

pytestmark = pytest.mark.parametrize("is_async", [False, True], ids=["sync", "async"])


async def test_auto_generates_uuid_key_on_post(is_async: bool) -> None:
    mock = MockAPI().ok({})
    async with make_client(is_async, mock) as client:
        await do_request(client, "post", "/customers", body={"name": "Ada"})
    assert UUID_RE.match(mock.last.headers["idempotency-key"] or "")


async def test_same_key_reused_across_automatic_retries(
    is_async: bool, sleeps: list[float]
) -> None:
    # Two transient failures then success — one logical POST, three attempts.
    mock = MockAPI()
    mock.fail(500, code="SYSTEM_INTERNAL_ERROR")
    mock.fail(503, code="SYSTEM_UPSTREAM_ERROR")
    mock.ok({})
    async with make_client(is_async, mock, max_retries=2) as client:
        await do_request(client, "post", "/subscriptions", body={})

    keys = mock.header_values("idempotency-key")
    assert len(keys) == 3
    assert UUID_RE.match(keys[0] or "")
    assert len(set(keys)) == 1  # the invariant: one key across all attempts


async def test_fresh_key_per_separate_logical_call(is_async: bool) -> None:
    mock = MockAPI().ok({}).ok({})
    async with make_client(is_async, mock) as client:
        await do_request(client, "post", "/customers", body={})
        await do_request(client, "post", "/customers", body={})

    first, second = mock.header_values("idempotency-key")
    assert first != second


async def test_explicit_idempotency_key_is_honored(is_async: bool) -> None:
    mock = MockAPI().ok({})
    async with make_client(is_async, mock) as client:
        await do_request(
            client,
            "post",
            "/settlements/payout",
            body={"amountInKobo": 100_000},
            options=RequestOptions(idempotency_key="payout-2026-07-05-001"),
        )
    assert mock.last.headers["idempotency-key"] == "payout-2026-07-05-001"


async def test_no_key_on_get_patch_delete(is_async: bool) -> None:
    mock = MockAPI().ok({}).ok({}).ok({})
    async with make_client(is_async, mock) as client:
        await do_request(client, "get", "/customers")
        await do_request(client, "patch", "/customers/x", body={"name": "B"})
        await do_request(client, "delete", "/customers/x/discount")

    for recorded in mock.requests:
        assert "idempotency-key" not in recorded.headers
