"""Test doubles: a recording httpx transport and typed dummy models.

``MockAPI`` queues responses and records every request that hits it, and works
unchanged for both the sync and async clients — ``httpx.MockTransport`` routes
sync and async calls through the same handler.
"""

from __future__ import annotations

import inspect
import json
from collections import deque
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Optional, Union

import httpx

from nombaone import AsyncNombaone, Nombaone
from nombaone._models import NombaModel

TEST_KEY = "nbo_sandbox_unit_test_key"
TEST_BASE_URL = "http://api.test"


class DummyModel(NombaModel):
    """A permissive model for exercising the transport without a real resource."""

    id: Optional[str] = None


@dataclass
class RecordedRequest:
    method: str
    path: str
    url: str
    headers: dict[str, str]
    query: dict[str, str]
    body: Any


class _Queued:
    __slots__ = ("headers", "payload", "raises", "status")

    def __init__(
        self,
        status: int,
        payload: Any,
        headers: Optional[dict[str, str]],
        raises: Optional[BaseException],
    ) -> None:
        self.status = status
        self.payload = payload
        self.headers = headers or {}
        self.raises = raises


class MockAPI:
    """Queue responses, then inspect what the SDK actually sent."""

    def __init__(self) -> None:
        self.requests: list[RecordedRequest] = []
        self._queue: deque[_Queued] = deque()

    # -- enqueue helpers --------------------------------------------------- #

    def ok(
        self,
        data: Any = None,
        *,
        pagination: Optional[dict[str, Any]] = None,
        request_id: str = "req_test",
        status: int = 200,
    ) -> MockAPI:
        envelope: dict[str, Any] = {
            "success": True,
            "statusCode": status,
            "data": {} if data is None else data,
            "meta": {"requestId": request_id},
        }
        if pagination is not None:
            envelope["pagination"] = pagination
        self._queue.append(_Queued(status, envelope, None, None))
        return self

    def fail(
        self,
        status: int,
        *,
        code: Optional[str] = None,
        message: str = "boom",
        hint: str = "",
        doc_url: str = "",
        fields: Optional[dict[str, list[str]]] = None,
        headers: Optional[dict[str, str]] = None,
        request_id: str = "req_err",
    ) -> MockAPI:
        error: dict[str, Any] = {"message": message, "hint": hint, "docUrl": doc_url}
        if code is not None:
            error["code"] = code
        if fields is not None:
            error["fields"] = fields
        envelope = {
            "success": False,
            "statusCode": status,
            "error": error,
            "meta": {"requestId": request_id},
        }
        self._queue.append(_Queued(status, envelope, headers, None))
        return self

    def raw(self, status: int, text: str, *, headers: Optional[dict[str, str]] = None) -> MockAPI:
        """Enqueue a non-JSON body (e.g. a proxy's HTML error page)."""
        self._queue.append(_Queued(status, text, headers, None))
        return self

    def raises(self, exc: BaseException) -> MockAPI:
        """Enqueue a transport-level exception instead of a response."""
        self._queue.append(_Queued(0, None, None, exc))
        return self

    # -- transport --------------------------------------------------------- #

    def _handle(self, request: httpx.Request) -> httpx.Response:
        body: Any = None
        if request.content:
            try:
                body = json.loads(request.content)
            except ValueError:
                body = request.content.decode("utf-8", "replace")
        # The wire path, percent-encoding preserved (``url.path`` would decode it).
        wire_path = request.url.raw_path.decode("ascii").split("?", 1)[0]
        self.requests.append(
            RecordedRequest(
                method=request.method,
                path=wire_path,
                url=str(request.url),
                headers={k.lower(): v for k, v in request.headers.items()},
                query=dict(request.url.params),
                body=body,
            )
        )
        if not self._queue:
            raise AssertionError("MockAPI received an unexpected request (queue empty)")
        item = self._queue.popleft()
        if item.raises is not None:
            raise item.raises
        if isinstance(item.payload, str):
            return httpx.Response(item.status, text=item.payload, headers=item.headers)
        return httpx.Response(item.status, json=item.payload, headers=item.headers)

    def transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(self._handle)

    # -- convenience accessors --------------------------------------------- #

    @property
    def last(self) -> RecordedRequest:
        return self.requests[-1]

    def header_values(self, name: str) -> list[Optional[str]]:
        return [r.headers.get(name.lower()) for r in self.requests]


def sync_client(mock: MockAPI, **kwargs: Any) -> Nombaone:
    return Nombaone(
        TEST_KEY,
        base_url=TEST_BASE_URL,
        http_client=httpx.Client(transport=mock.transport()),
        **kwargs,
    )


def async_client(mock: MockAPI, **kwargs: Any) -> AsyncNombaone:
    return AsyncNombaone(
        TEST_KEY,
        base_url=TEST_BASE_URL,
        http_client=httpx.AsyncClient(transport=mock.transport()),
        **kwargs,
    )


@asynccontextmanager
async def make_client(
    is_async: bool, mock: MockAPI, **kwargs: Any
) -> AsyncIterator[Union[Nombaone, AsyncNombaone]]:
    """Yield a sync or async client (chosen by ``is_async``), closed on exit.

    Lets one parametrized test body exercise both clients — pair with
    :func:`do_request`, which awaits the async result and returns the sync one
    directly.
    """
    if is_async:
        aclient = async_client(mock, **kwargs)
        try:
            yield aclient
        finally:
            await aclient.aclose()
    else:
        sclient = sync_client(mock, **kwargs)
        try:
            yield sclient
        finally:
            sclient.close()


async def do_request(
    client: Union[Nombaone, AsyncNombaone], method: str, path: str, **kwargs: Any
) -> Any:
    """Call ``client._request`` and normalize sync/async into a single await."""
    kwargs.setdefault("cast_to", DummyModel)
    result = client._request(method, path, **kwargs)
    if inspect.isawaitable(result):
        return await result
    return result


async def do_list(
    client: Union[Nombaone, AsyncNombaone], method: str, path: str, **kwargs: Any
) -> Any:
    """Call ``client._request_page`` and normalize sync/async into one await."""
    kwargs.setdefault("item_cast", DummyModel)
    result = client._request_page(method, path, **kwargs)
    if inspect.isawaitable(result):
        return await result
    return result


async def collect(page: Any) -> list[Any]:
    """Drain a SyncPage or AsyncPage into a list of items (auto-paginating)."""
    if hasattr(page, "__aiter__"):
        return [item async for item in page]
    return list(page)


async def advance_page(page: Any) -> Any:
    """Call ``page.next_page()`` for either page type."""
    result = page.next_page()
    if inspect.isawaitable(result):
        return await result
    return result


async def maybe_await(value: Any) -> Any:
    """Await ``value`` if it is awaitable (async resource call), else return it.

    Lets one parametrized test body call ``client.customers.create(...)`` against
    both the sync client (returns the model) and the async one (returns a
    coroutine).
    """
    if inspect.isawaitable(value):
        return await value
    return value
