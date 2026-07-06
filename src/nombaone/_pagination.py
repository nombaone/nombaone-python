"""Cursor pagination.

The API paginates forward-only with an opaque cursor — no page numbers, no total
counts. Every ``list`` method returns a page that works three ways:

- read ``page.data`` for just this page (plus ``page.pagination``);
- call ``page.next_page()`` to step manually; or
- iterate the page directly to walk **every** item across **every** page, with
  the cursor threaded for you.

``SyncPage`` is a plain iterable; ``AsyncPage`` is an async iterable. Both carry
the same filters forward when fetching the next page.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Iterator
from typing import Callable, Generic, Optional, TypeVar

from ._models import NombaModel, ResponseInfo

ModelT = TypeVar("ModelT", bound=NombaModel)


class Pagination(NombaModel):
    """The cursor block returned at the top level of every list response."""

    #: The page size that was applied (1–100; the API default is 20).
    limit: int
    #: Whether more items exist beyond this page.
    has_more: bool
    #: Opaque cursor for the next page, or ``None`` when :attr:`has_more` is false.
    next_cursor: Optional[str] = None


class _BasePage(Generic[ModelT]):
    """Fields and predicates common to both page types."""

    def __init__(
        self,
        *,
        data: list[ModelT],
        pagination: Pagination,
        response_info: ResponseInfo,
    ) -> None:
        #: The items on this page.
        self.data: list[ModelT] = data
        #: The cursor block: ``limit`` / ``has_more`` / ``next_cursor``.
        self.pagination = pagination
        self._response_info = response_info

    @property
    def last_response(self) -> ResponseInfo:
        """The request id and raw HTTP response for this page's fetch."""
        return self._response_info

    def has_next_page(self) -> bool:
        """Whether another page exists (check this before :meth:`next_page`)."""
        return self.pagination.has_more and self.pagination.next_cursor is not None

    def __len__(self) -> int:
        return len(self.data)


class SyncPage(_BasePage[ModelT]):
    """One page of a synchronous ``list``, and an iterator over all that follow.

    ::

        # Just this page:
        page = nombaone.customers.list(limit=50)
        for customer in page.data:
            ...

        # Every customer across every page (cursors handled for you):
        for customer in nombaone.customers.list():
            print(customer.email)
    """

    def __init__(
        self,
        *,
        data: list[ModelT],
        pagination: Pagination,
        response_info: ResponseInfo,
        fetch_next: Callable[[str], SyncPage[ModelT]],
    ) -> None:
        super().__init__(data=data, pagination=pagination, response_info=response_info)
        self._fetch_next = fetch_next

    def next_page(self) -> SyncPage[ModelT]:
        """Fetch the next page (same filters, next cursor)."""
        cursor = self.pagination.next_cursor
        if not self.has_next_page() or cursor is None:
            raise ValueError(
                "No next page available — check has_next_page() before calling next_page()."
            )
        return self._fetch_next(cursor)

    def iter_pages(self) -> Iterator[SyncPage[ModelT]]:
        """Iterate page objects, this page first."""
        page: SyncPage[ModelT] = self
        while True:
            yield page
            if not page.has_next_page():
                return
            page = page.next_page()

    def __iter__(self) -> Iterator[ModelT]:
        for page in self.iter_pages():
            yield from page.data


class AsyncPage(_BasePage[ModelT]):
    """One page of an asynchronous ``list``, and an async iterator over the rest.

    ::

        # Just this page:
        page = await nombaone.customers.list(limit=50)

        # Every customer across every page:
        async for customer in await nombaone.customers.list():
            print(customer.email)
    """

    def __init__(
        self,
        *,
        data: list[ModelT],
        pagination: Pagination,
        response_info: ResponseInfo,
        fetch_next: Callable[[str], Awaitable[AsyncPage[ModelT]]],
    ) -> None:
        super().__init__(data=data, pagination=pagination, response_info=response_info)
        self._fetch_next = fetch_next

    async def next_page(self) -> AsyncPage[ModelT]:
        """Fetch the next page (same filters, next cursor)."""
        cursor = self.pagination.next_cursor
        if not self.has_next_page() or cursor is None:
            raise ValueError(
                "No next page available — check has_next_page() before calling next_page()."
            )
        return await self._fetch_next(cursor)

    async def iter_pages(self) -> AsyncIterator[AsyncPage[ModelT]]:
        """Iterate page objects, this page first."""
        page: AsyncPage[ModelT] = self
        while True:
            yield page
            if not page.has_next_page():
                return
            page = await page.next_page()

    def __aiter__(self) -> AsyncIterator[ModelT]:
        return self._iterate_items()

    async def _iterate_items(self) -> AsyncIterator[ModelT]:
        async for page in self.iter_pages():
            for item in page.data:
                yield item
