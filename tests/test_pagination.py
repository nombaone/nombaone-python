"""Cursor pagination: single page, manual stepping, and auto-iteration."""

from __future__ import annotations

import pytest

from .helpers import MockAPI, advance_page, collect, do_list, make_client

both = pytest.mark.parametrize("is_async", [False, True], ids=["sync", "async"])


def _three_pages() -> MockAPI:
    mock = MockAPI()
    mock.ok(
        [{"id": "1"}, {"id": "2"}],
        pagination={"limit": 2, "hasMore": True, "nextCursor": "c1"},
    )
    mock.ok(
        [{"id": "3"}, {"id": "4"}],
        pagination={"limit": 2, "hasMore": True, "nextCursor": "c2"},
    )
    mock.ok(
        [{"id": "5"}],
        pagination={"limit": 2, "hasMore": False, "nextCursor": None},
    )
    return mock


@both
async def test_single_page_exposes_data_and_pagination(is_async: bool) -> None:
    mock = MockAPI().ok(
        [{"id": "1"}, {"id": "2"}],
        pagination={"limit": 2, "hasMore": True, "nextCursor": "c1"},
        request_id="req_page1",
    )
    async with make_client(is_async, mock) as client:
        page = await do_list(client, "get", "/customers", query={"limit": 2})
    assert [item.id for item in page.data] == ["1", "2"]
    assert page.pagination.limit == 2
    assert page.pagination.has_more is True
    assert page.pagination.next_cursor == "c1"
    assert page.has_next_page() is True
    assert page.last_response.request_id == "req_page1"
    assert len(page) == 2


@both
async def test_auto_iteration_walks_all_pages(is_async: bool) -> None:
    async with make_client(is_async, _three_pages()) as client:
        page = await do_list(client, "get", "/customers", query={"status": "active", "limit": 2})
        ids = [item.id for item in await collect(page)]
    assert ids == ["1", "2", "3", "4", "5"]


@both
async def test_auto_iteration_threads_cursor_and_preserves_filters(is_async: bool) -> None:
    mock = _three_pages()
    async with make_client(is_async, mock) as client:
        page = await do_list(client, "get", "/customers", query={"status": "active", "limit": 2})
        await collect(page)

    assert len(mock.requests) == 3
    assert mock.requests[0].query == {"status": "active", "limit": "2"}
    assert mock.requests[1].query == {"status": "active", "limit": "2", "cursor": "c1"}
    assert mock.requests[2].query == {"status": "active", "limit": "2", "cursor": "c2"}


@both
async def test_manual_stepping(is_async: bool) -> None:
    mock = _three_pages()
    async with make_client(is_async, mock) as client:
        page1 = await do_list(client, "get", "/customers", query={"limit": 2})
        assert [i.id for i in page1.data] == ["1", "2"]

        page2 = await advance_page(page1)
        assert [i.id for i in page2.data] == ["3", "4"]
        assert page2.has_next_page() is True

        page3 = await advance_page(page2)
        assert [i.id for i in page3.data] == ["5"]
        assert page3.has_next_page() is False


@both
async def test_next_page_past_the_end_raises(is_async: bool) -> None:
    mock = MockAPI().ok(
        [{"id": "1"}],
        pagination={"limit": 20, "hasMore": False, "nextCursor": None},
    )
    async with make_client(is_async, mock) as client:
        page = await do_list(client, "get", "/customers")
        with pytest.raises(ValueError, match="No next page"):
            await advance_page(page)


@both
async def test_items_carry_response_metadata(is_async: bool) -> None:
    mock = MockAPI().ok(
        [{"id": "1"}],
        pagination={"limit": 20, "hasMore": False, "nextCursor": None},
        request_id="req_items",
    )
    async with make_client(is_async, mock) as client:
        page = await do_list(client, "get", "/customers")
    assert page.data[0].last_response is not None
    assert page.data[0].last_response.request_id == "req_items"


@both
async def test_missing_pagination_block_defaults_to_single_page(is_async: bool) -> None:
    # A list response without a pagination block is treated as terminal.
    mock = MockAPI().ok([{"id": "1"}, {"id": "2"}])
    async with make_client(is_async, mock) as client:
        page = await do_list(client, "get", "/events")
        ids = [item.id for item in await collect(page)]
    assert ids == ["1", "2"]
    assert page.has_next_page() is False
