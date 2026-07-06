"""Webhook endpoints — register and manage the URLs that receive signed events.

To *verify* incoming deliveries in your handler, use ``nombaone.webhooks`` (the
crypto helper), not this REST resource.
"""

from __future__ import annotations

import builtins
from typing import Optional, Union

from .._models import NOT_GIVEN, NombaModel, NotGiven, RequestOptions
from .._pagination import AsyncPage, SyncPage
from .._utils import seg
from ._base import AsyncAPIResource, SyncAPIResource

__all__ = [
    "WebhookEndpoint",
    "WebhookEndpointWithSecret",
    "RotatedWebhookSecret",
    "WebhookDelivery",
    "WebhookEndpoints",
    "AsyncWebhookEndpoints",
    "WebhookEndpointDeliveries",
    "AsyncWebhookEndpointDeliveries",
]


class WebhookEndpoint(NombaModel):
    """A URL you registered to receive signed event deliveries."""

    #: Always ``"webhook"``.
    domain: str
    #: ``nbo…whk``
    id: str
    url: str
    #: Event types fanned out to this endpoint; ``["*"]`` means everything.
    enabled_events: list[str] = []
    #: Display prefix of the signing secret (the full secret is shown once).
    signing_secret_prefix: str
    disabled_at: Optional[str] = None
    created_at: str


class WebhookEndpointWithSecret(WebhookEndpoint):
    """Returned by ``create`` only — the one time the full secret is visible."""

    #: The full signing secret. **Shown exactly once** — store it now; it is not
    #: recoverable later (only rotatable).
    signing_secret: str


class RotatedWebhookSecret(NombaModel):
    """Returned by ``rotate_secret`` — again, the only time this secret is visible."""

    #: Always ``"webhook_secret"``.
    domain: str
    id: str
    #: The new full signing secret — shown exactly once.
    signing_secret: str
    signing_secret_prefix: str


class WebhookDelivery(NombaModel):
    """One attempt-tracked delivery of an event to one endpoint."""

    #: Always ``"webhook_delivery"``.
    domain: str
    #: ``nbo…whd``
    id: str
    event_type: str
    endpoint_id: str
    #: The domain event this delivery carries (``nbo…evt``) — the dedupe key.
    event_id: str
    #: ``pending`` | ``succeeded`` | ``failed`` | ``dead``.
    status: str
    attempts: int
    next_attempt_at: Optional[str] = None
    last_attempt_at: Optional[str] = None
    response_status: Optional[int] = None
    replayed_at: Optional[str] = None
    replay_count: int
    created_at: str


class WebhookEndpointDeliveries(SyncAPIResource):
    """Deliveries under an endpoint: inspect and replay."""

    def list(
        self,
        endpoint_id: str,
        *,
        status: Union[str, NotGiven] = NOT_GIVEN,
        event_type: Union[str, NotGiven] = NOT_GIVEN,
        endpoint: Union[str, NotGiven] = NOT_GIVEN,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        cursor: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> SyncPage[WebhookDelivery]:
        """List an endpoint's deliveries, newest first."""
        return self._client._request_page(
            "get",
            f"/webhooks/{seg(endpoint_id)}/deliveries",
            item_cast=WebhookDelivery,
            query={
                "status": status,
                "eventType": event_type,
                "endpoint": endpoint,
                "limit": limit,
                "cursor": cursor,
            },
            options=options,
        )

    def retrieve(
        self, endpoint_id: str, delivery_id: str, *, options: Optional[RequestOptions] = None
    ) -> WebhookDelivery:
        """Retrieve one delivery."""
        return self._client._request(
            "get",
            f"/webhooks/{seg(endpoint_id)}/deliveries/{seg(delivery_id)}",
            cast_to=WebhookDelivery,
            options=options,
        )

    def replay(
        self, endpoint_id: str, delivery_id: str, *, options: Optional[RequestOptions] = None
    ) -> WebhookDelivery:
        """Redeliver a past delivery.

        The **original event id is kept**, so a receiver that dedupes on
        ``event.id`` will correctly treat it as already-seen.
        """
        return self._client._request(
            "post",
            f"/webhooks/{seg(endpoint_id)}/deliveries/{seg(delivery_id)}/replay",
            cast_to=WebhookDelivery,
            body={},
            options=options,
        )


class AsyncWebhookEndpointDeliveries(AsyncAPIResource):
    """Deliveries under an endpoint (async)."""

    async def list(
        self,
        endpoint_id: str,
        *,
        status: Union[str, NotGiven] = NOT_GIVEN,
        event_type: Union[str, NotGiven] = NOT_GIVEN,
        endpoint: Union[str, NotGiven] = NOT_GIVEN,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        cursor: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> AsyncPage[WebhookDelivery]:
        """List an endpoint's deliveries, newest first. See :meth:`WebhookEndpointDeliveries.list`."""
        return await self._client._request_page(
            "get",
            f"/webhooks/{seg(endpoint_id)}/deliveries",
            item_cast=WebhookDelivery,
            query={
                "status": status,
                "eventType": event_type,
                "endpoint": endpoint,
                "limit": limit,
                "cursor": cursor,
            },
            options=options,
        )

    async def retrieve(
        self, endpoint_id: str, delivery_id: str, *, options: Optional[RequestOptions] = None
    ) -> WebhookDelivery:
        """Retrieve one delivery. See :meth:`WebhookEndpointDeliveries.retrieve`."""
        return await self._client._request(
            "get",
            f"/webhooks/{seg(endpoint_id)}/deliveries/{seg(delivery_id)}",
            cast_to=WebhookDelivery,
            options=options,
        )

    async def replay(
        self, endpoint_id: str, delivery_id: str, *, options: Optional[RequestOptions] = None
    ) -> WebhookDelivery:
        """Redeliver a past delivery. See :meth:`WebhookEndpointDeliveries.replay`."""
        return await self._client._request(
            "post",
            f"/webhooks/{seg(endpoint_id)}/deliveries/{seg(delivery_id)}/replay",
            cast_to=WebhookDelivery,
            body={},
            options=options,
        )


class WebhookEndpoints(SyncAPIResource):
    """Webhook endpoints — register and manage the URLs that receive signed events."""

    def __init__(self, client) -> None:  # type: ignore[no-untyped-def]
        super().__init__(client)
        #: Deliveries under an endpoint.
        self.deliveries = WebhookEndpointDeliveries(client)

    def create(
        self,
        *,
        url: str,
        enabled_events: Union[builtins.list[str], NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> WebhookEndpointWithSecret:
        """Register an endpoint.

        The response includes the full ``signing_secret`` **exactly once** — store
        it in your secret manager immediately.

        Example::

            endpoint = nombaone.webhook_endpoints.create(
                url="https://example.com/nombaone/webhooks",
                enabled_events=["invoice.paid", "invoice.payment_failed"],
            )
            store_secret("NOMBAONE_WEBHOOK_SECRET", endpoint.signing_secret)
        """
        return self._client._request(
            "post",
            "/webhooks",
            cast_to=WebhookEndpointWithSecret,
            body={"url": url, "enabledEvents": enabled_events},
            options=options,
        )

    def retrieve(
        self, endpoint_id: str, *, options: Optional[RequestOptions] = None
    ) -> WebhookEndpoint:
        """Retrieve an endpoint by id."""
        return self._client._request(
            "get", f"/webhooks/{seg(endpoint_id)}", cast_to=WebhookEndpoint, options=options
        )

    def update(
        self,
        endpoint_id: str,
        *,
        url: Union[str, NotGiven] = NOT_GIVEN,
        enabled_events: Union[builtins.list[str], NotGiven] = NOT_GIVEN,
        disabled: Union[bool, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> WebhookEndpoint:
        """Update url, event subscription, or enabled state (``disabled=True`` pauses)."""
        return self._client._request(
            "patch",
            f"/webhooks/{seg(endpoint_id)}",
            cast_to=WebhookEndpoint,
            body={"url": url, "enabledEvents": enabled_events, "disabled": disabled},
            options=options,
        )

    def list(
        self,
        *,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        cursor: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> SyncPage[WebhookEndpoint]:
        """List your endpoints."""
        return self._client._request_page(
            "get",
            "/webhooks",
            item_cast=WebhookEndpoint,
            query={"limit": limit, "cursor": cursor},
            options=options,
        )

    def delete(
        self, endpoint_id: str, *, options: Optional[RequestOptions] = None
    ) -> WebhookEndpoint:
        """Delete an endpoint. Pending deliveries to it are retired."""
        return self._client._request(
            "delete", f"/webhooks/{seg(endpoint_id)}", cast_to=WebhookEndpoint, options=options
        )

    def rotate_secret(
        self, endpoint_id: str, *, options: Optional[RequestOptions] = None
    ) -> RotatedWebhookSecret:
        """Rotate the signing secret.

        The new secret is returned **exactly once**; the old one is briefly honored
        so you can roll without dropping in-flight deliveries.
        """
        return self._client._request(
            "post",
            f"/webhooks/{seg(endpoint_id)}/rotate-secret",
            cast_to=RotatedWebhookSecret,
            body={},
            options=options,
        )


class AsyncWebhookEndpoints(AsyncAPIResource):
    """Webhook endpoints — register and manage receiving URLs (async)."""

    def __init__(self, client) -> None:  # type: ignore[no-untyped-def]
        super().__init__(client)
        #: Deliveries under an endpoint.
        self.deliveries = AsyncWebhookEndpointDeliveries(client)

    async def create(
        self,
        *,
        url: str,
        enabled_events: Union[builtins.list[str], NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> WebhookEndpointWithSecret:
        """Register an endpoint (returns the secret once). See :meth:`WebhookEndpoints.create`."""
        return await self._client._request(
            "post",
            "/webhooks",
            cast_to=WebhookEndpointWithSecret,
            body={"url": url, "enabledEvents": enabled_events},
            options=options,
        )

    async def retrieve(
        self, endpoint_id: str, *, options: Optional[RequestOptions] = None
    ) -> WebhookEndpoint:
        """Retrieve an endpoint by id. See :meth:`WebhookEndpoints.retrieve`."""
        return await self._client._request(
            "get", f"/webhooks/{seg(endpoint_id)}", cast_to=WebhookEndpoint, options=options
        )

    async def update(
        self,
        endpoint_id: str,
        *,
        url: Union[str, NotGiven] = NOT_GIVEN,
        enabled_events: Union[builtins.list[str], NotGiven] = NOT_GIVEN,
        disabled: Union[bool, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> WebhookEndpoint:
        """Update an endpoint. See :meth:`WebhookEndpoints.update`."""
        return await self._client._request(
            "patch",
            f"/webhooks/{seg(endpoint_id)}",
            cast_to=WebhookEndpoint,
            body={"url": url, "enabledEvents": enabled_events, "disabled": disabled},
            options=options,
        )

    async def list(
        self,
        *,
        limit: Union[int, NotGiven] = NOT_GIVEN,
        cursor: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> AsyncPage[WebhookEndpoint]:
        """List your endpoints. See :meth:`WebhookEndpoints.list`."""
        return await self._client._request_page(
            "get",
            "/webhooks",
            item_cast=WebhookEndpoint,
            query={"limit": limit, "cursor": cursor},
            options=options,
        )

    async def delete(
        self, endpoint_id: str, *, options: Optional[RequestOptions] = None
    ) -> WebhookEndpoint:
        """Delete an endpoint. See :meth:`WebhookEndpoints.delete`."""
        return await self._client._request(
            "delete", f"/webhooks/{seg(endpoint_id)}", cast_to=WebhookEndpoint, options=options
        )

    async def rotate_secret(
        self, endpoint_id: str, *, options: Optional[RequestOptions] = None
    ) -> RotatedWebhookSecret:
        """Rotate the signing secret (returned once). See :meth:`WebhookEndpoints.rotate_secret`."""
        return await self._client._request(
            "post",
            f"/webhooks/{seg(endpoint_id)}/rotate-secret",
            cast_to=RotatedWebhookSecret,
            body={},
            options=options,
        )
