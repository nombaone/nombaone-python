"""Retry policy: what is retried, what is not, and how the delay is chosen."""

from __future__ import annotations

import asyncio

import httpx
import pytest

from nombaone import APIConnectionError, APIError, APITimeoutError, ConflictError, ServerError

from .helpers import MockAPI, do_request, make_client

both = pytest.mark.parametrize("is_async", [False, True], ids=["sync", "async"])


@both
@pytest.mark.parametrize("status", [408, 429, 500, 502, 503, 504])
async def test_retries_transient_statuses_then_succeeds(
    is_async: bool, status: int, sleeps: list[float]
) -> None:
    mock = MockAPI().fail(status, code="X").ok({})
    async with make_client(is_async, mock, max_retries=2) as client:
        await do_request(client, "get", "/things")
    assert len(mock.requests) == 2


@both
async def test_retries_connection_error_then_succeeds(is_async: bool, sleeps: list[float]) -> None:
    mock = MockAPI().raises(httpx.ConnectError("boom")).ok({})
    async with make_client(is_async, mock, max_retries=2) as client:
        await do_request(client, "get", "/things")
    assert len(mock.requests) == 2


@both
async def test_retries_timeout_then_succeeds(is_async: bool, sleeps: list[float]) -> None:
    mock = MockAPI().raises(httpx.ReadTimeout("slow")).ok({})
    async with make_client(is_async, mock, max_retries=2) as client:
        await do_request(client, "get", "/things")
    assert len(mock.requests) == 2


@both
async def test_honors_retry_after_header(is_async: bool, sleeps: list[float]) -> None:
    mock = MockAPI().fail(429, code="RATE_LIMIT_EXCEEDED", headers={"retry-after": "7"}).ok({})
    async with make_client(is_async, mock, max_retries=2) as client:
        await do_request(client, "get", "/things")
    assert sleeps == [7.0]


@both
@pytest.mark.parametrize("status", [400, 401, 403, 404, 422])
async def test_does_not_retry_other_4xx(is_async: bool, status: int, sleeps: list[float]) -> None:
    mock = MockAPI().fail(status, code="X").ok({})
    async with make_client(is_async, mock, max_retries=2) as client:
        with pytest.raises(APIError):
            await do_request(client, "get", "/things")
    assert len(mock.requests) == 1  # no retry
    assert sleeps == []


@both
async def test_409_in_progress_is_retried(is_async: bool, sleeps: list[float]) -> None:
    mock = MockAPI().fail(409, code="IDEMPOTENCY_IN_PROGRESS").ok({})
    async with make_client(is_async, mock, max_retries=2) as client:
        await do_request(client, "post", "/subscriptions", body={})
    assert len(mock.requests) == 2


@both
async def test_other_409_is_not_retried(is_async: bool, sleeps: list[float]) -> None:
    mock = MockAPI().fail(409, code="CUSTOMER_EMAIL_TAKEN").ok({})
    async with make_client(is_async, mock, max_retries=2) as client:
        with pytest.raises(ConflictError):
            await do_request(client, "post", "/customers", body={})
    assert len(mock.requests) == 1


@both
async def test_max_retries_zero_disables_retry(is_async: bool, sleeps: list[float]) -> None:
    mock = MockAPI().fail(500, code="SYSTEM_INTERNAL_ERROR").ok({})
    async with make_client(is_async, mock, max_retries=0) as client:
        with pytest.raises(ServerError):
            await do_request(client, "get", "/things")
    assert len(mock.requests) == 1


@both
async def test_exhausts_retries_then_raises(is_async: bool, sleeps: list[float]) -> None:
    mock = MockAPI()
    for _ in range(3):
        mock.fail(500, code="SYSTEM_INTERNAL_ERROR")
    async with make_client(is_async, mock, max_retries=2) as client:
        with pytest.raises(ServerError):
            await do_request(client, "get", "/things")
    assert len(mock.requests) == 3  # maxRetries(2) + 1


@both
async def test_timeout_exhaustion_raises_timeout_error(is_async: bool, sleeps: list[float]) -> None:
    mock = MockAPI()
    for _ in range(3):
        mock.raises(httpx.ReadTimeout("slow"))
    async with make_client(is_async, mock, max_retries=2) as client:
        with pytest.raises(APITimeoutError):
            await do_request(client, "get", "/things")
    assert len(mock.requests) == 3


@both
async def test_connection_exhaustion_raises_connection_error(
    is_async: bool, sleeps: list[float]
) -> None:
    mock = MockAPI()
    for _ in range(3):
        mock.raises(httpx.ConnectError("down"))
    async with make_client(is_async, mock, max_retries=2) as client:
        with pytest.raises(APIConnectionError):
            await do_request(client, "get", "/things")
    assert len(mock.requests) == 3


async def test_per_call_options_override_client_defaults(sleeps: list[float]) -> None:
    from nombaone import RequestOptions

    # Client default is 2 retries; the per-call option disables them.
    mock = MockAPI().fail(500, code="SYSTEM_INTERNAL_ERROR").ok({})
    async with make_client(False, mock, max_retries=2) as client:
        with pytest.raises(ServerError):
            await do_request(client, "get", "/things", options=RequestOptions(max_retries=0))
    assert len(mock.requests) == 1


async def test_user_cancellation_is_not_retried() -> None:
    """An in-flight ``asyncio.CancelledError`` propagates untouched — never retried."""
    mock = MockAPI().raises(asyncio.CancelledError()).ok({})
    async with make_client(True, mock, max_retries=2) as client:
        with pytest.raises(asyncio.CancelledError):
            await do_request(client, "get", "/things")
    assert len(mock.requests) == 1
