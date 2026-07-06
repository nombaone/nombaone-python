"""Events — the append-only domain-event log behind every webhook."""

from __future__ import annotations

from typing import Optional, Union

from .._models import NOT_GIVEN, NombaModel, NotGiven, RequestOptions
from .._pagination import AsyncPage, SyncPage
from .._utils import seg
from ._base import AsyncAPIResource, SyncAPIResource
from ._shared import DomainEvent

__all__ = ["EventCatalogEntry", "Events", "AsyncEvents"]


class EventCatalogEntry(NombaModel):
    """One catalog entry: when the event fires and which ``data`` keys it carries."""

    when: str
    payload: list[str] = []


class Events(SyncAPIResource):
    """Events — the log behind every webhook.

    Webhook delivery is at-least-once; this log is your reconciliation backstop
    when a delivery was missed or you need to backfill.
    """

    def list(
        self,
        *,
        type: Union[str, NotGiven] = NOT_GIVEN,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        cursor: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> SyncPage[DomainEvent]:
        """List events, newest first. Filter to one catalog ``type`` (e.g. ``invoice.paid``).

        Example::

            for event in nombaone.events.list(type="invoice.paid"):
                print(event.id, event.payload)
        """
        return self._client._request_page(
            "get",
            "/events",
            item_cast=DomainEvent,
            query={"type": type, "limit": limit, "cursor": cursor},
            options=options,
        )

    def retrieve(self, event_id: str, *, options: Optional[RequestOptions] = None) -> DomainEvent:
        """Retrieve one event by id (``nbo…evt``)."""
        return self._client._request(
            "get", f"/events/{seg(event_id)}", cast_to=DomainEvent, options=options
        )

    def catalog(self, *, options: Optional[RequestOptions] = None) -> dict[str, EventCatalogEntry]:
        """The machine-readable event catalog.

        Every event type the platform can emit, keyed by type, with a description
        and its ``data`` keys — useful for building subscription pickers or codegen.
        """
        data = self._client._request_raw("get", "/events/catalog", options=options)
        return {key: EventCatalogEntry.model_validate(value) for key, value in data.items()}


class AsyncEvents(AsyncAPIResource):
    """Events — the log behind every webhook (async)."""

    async def list(
        self,
        *,
        type: Union[str, NotGiven] = NOT_GIVEN,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        cursor: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> AsyncPage[DomainEvent]:
        """List events, newest first. See :meth:`Events.list`."""
        return await self._client._request_page(
            "get",
            "/events",
            item_cast=DomainEvent,
            query={"type": type, "limit": limit, "cursor": cursor},
            options=options,
        )

    async def retrieve(
        self, event_id: str, *, options: Optional[RequestOptions] = None
    ) -> DomainEvent:
        """Retrieve one event by id. See :meth:`Events.retrieve`."""
        return await self._client._request(
            "get", f"/events/{seg(event_id)}", cast_to=DomainEvent, options=options
        )

    async def catalog(
        self, *, options: Optional[RequestOptions] = None
    ) -> dict[str, EventCatalogEntry]:
        """The machine-readable event catalog. See :meth:`Events.catalog`."""
        data = await self._client._request_raw("get", "/events/catalog", options=options)
        return {key: EventCatalogEntry.model_validate(value) for key, value in data.items()}
