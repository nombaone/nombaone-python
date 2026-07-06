"""The NombaOne clients — sync :class:`Nombaone` and async :class:`AsyncNombaone`.

Both derive from :class:`BaseClient`, which owns everything that does not touch
the network: key-to-host derivation, request preparation (including the
compute-idempotency-key-once invariant), and envelope processing. The two
concrete clients differ only in their retry loop — ``time.sleep`` + an
``httpx.Client`` versus ``asyncio.sleep`` + an ``httpx.AsyncClient``.
"""

from __future__ import annotations

import asyncio
import json
import os
import time
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Optional, TypeVar

import httpx

from ._constants import (
    API_PREFIX,
    BASE_URLS,
    DEFAULT_MAX_RETRIES,
    DEFAULT_TIMEOUT,
    RETRYABLE_CONFLICT_CODE,
    RETRYABLE_STATUS_CODES,
)
from ._envelope import parse_success_envelope
from ._exceptions import APIConnectionError, APIError, APITimeoutError, NombaoneError
from ._models import NombaModel, RequestOptions, ResponseInfo, attach_response
from ._pagination import AsyncPage, Pagination, SyncPage
from ._utils import (
    build_body,
    build_query,
    full_jitter_backoff,
    generate_idempotency_key,
    merge_headers,
    parse_retry_after,
)
from ._version import __version__
from .resources.coupons import AsyncCoupons, Coupons
from .resources.customers import AsyncCustomers, Customers
from .resources.events import AsyncEvents, Events
from .resources.invoices import AsyncInvoices, Invoices
from .resources.mandates import AsyncMandates, Mandates
from .resources.metrics import AsyncMetrics, Metrics
from .resources.organization import AsyncOrganization, Organization
from .resources.payment_methods import AsyncPaymentMethods, PaymentMethods
from .resources.plans import AsyncPlans, Plans
from .resources.prices import AsyncPrices, Prices
from .resources.sandbox import AsyncSandbox, Sandbox
from .resources.settlements import AsyncSettlements, Settlements
from .resources.subscriptions import AsyncSubscriptions, Subscriptions
from .resources.webhook_endpoints import AsyncWebhookEndpoints, WebhookEndpoints
from .webhooks import Webhooks

ModelT = TypeVar("ModelT", bound=NombaModel)

_ENV_API_KEY = "NOMBAONE_API_KEY"

_EMPTY_PAGINATION = {"limit": 0, "hasMore": False, "nextCursor": None}


@dataclass(frozen=True)
class PreparedRequest:
    """Everything needed to send one logical call, computed once before retries."""

    method: str
    path: str
    url: str
    headers: dict[str, str]
    content: Optional[bytes]
    params: dict[str, Any]
    timeout: float
    max_retries: int


def _derive_mode(api_key: str) -> Optional[str]:
    if api_key.startswith("nbo_sandbox_"):
        return "sandbox"
    if api_key.startswith("nbo_live_"):
        return "live"
    return None


def _is_retryable_status(status_code: int, code: str) -> bool:
    """Retry 408/429/5xx unconditionally, and 409 only for our own in-flight key."""
    return status_code in RETRYABLE_STATUS_CODES or (
        status_code == 409 and code == RETRYABLE_CONFLICT_CODE
    )


class BaseClient:
    """Shared, network-free foundation for both clients.

    Not instantiated directly — use :class:`Nombaone` or :class:`AsyncNombaone`.
    """

    #: The environment this client talks to, derived from the key prefix.
    mode: str
    #: The API origin in use (no ``/v1``).
    base_url: str

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: Optional[str] = None,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        default_headers: Optional[Mapping[str, str]] = None,
    ) -> None:
        resolved_key = api_key or os.environ.get(_ENV_API_KEY)
        if not resolved_key:
            raise NombaoneError(
                "Missing API key — set the NOMBAONE_API_KEY environment variable, or pass "
                'one: Nombaone("nbo_sandbox_…"). Create keys in the dashboard under API keys.'
            )

        mode = _derive_mode(resolved_key)
        if mode is None and not base_url:
            raise NombaoneError(
                'Unrecognized API key format — expected a key starting with "nbo_sandbox_" '
                'or "nbo_live_". Copy the key exactly as shown in the dashboard, or pass an '
                "explicit base_url if you are targeting a custom host."
            )

        self._api_key = resolved_key
        self.mode = mode or "sandbox"
        self.base_url = (base_url or BASE_URLS[self.mode]).rstrip("/")
        self._timeout = timeout
        self._max_retries = max(0, max_retries)
        self._default_headers = dict(default_headers) if default_headers else None

    # -- request preparation (pure) ---------------------------------------- #

    def _prepare(
        self,
        method: str,
        path: str,
        body: Optional[Mapping[str, Any]],
        query: Optional[Mapping[str, Any]],
        options: Optional[RequestOptions],
    ) -> PreparedRequest:
        options = options or RequestOptions()
        method_upper = method.upper()

        computed: dict[str, Optional[str]] = {
            "authorization": f"Bearer {self._api_key}",
            "accept": "application/json",
            "user-agent": f"nombaone-python/{__version__}",
        }

        content: Optional[bytes] = None
        if body is not None:
            content = json.dumps(build_body(body), separators=(",", ":")).encode("utf-8")
            computed["content-type"] = "application/json"

        # The Idempotency-Key is computed ONCE here, before the retry loop, so
        # every automatic retry replays the same logical operation instead of
        # creating a new one. This is the SDK's single most important behavior.
        if method_upper == "POST":
            computed["idempotency-key"] = options.idempotency_key or generate_idempotency_key()

        headers = merge_headers(computed, self._default_headers, options.headers)

        params = build_query(query)
        if options.query:
            params.update(build_query(options.query))

        return PreparedRequest(
            method=method_upper,
            path=path,
            url=f"{self.base_url}{API_PREFIX}{path}",
            headers=headers,
            content=content,
            params=params,
            timeout=options.timeout if options.timeout is not None else self._timeout,
            max_retries=(
                max(0, options.max_retries)
                if options.max_retries is not None
                else self._max_retries
            ),
        )

    # -- response processing (pure) ---------------------------------------- #

    @staticmethod
    def _safe_json(response: httpx.Response) -> Any:
        try:
            return response.json()
        except Exception:
            return None

    @staticmethod
    def _response_info(response: httpx.Response, request_id: Optional[str]) -> ResponseInfo:
        return ResponseInfo(
            request_id=request_id,
            status_code=response.status_code,
            headers=response.headers,
            http_response=response,
        )

    def _process(
        self,
        response: httpx.Response,
        parsed_body: Any,
        cast_to: type[ModelT],
    ) -> ModelT:
        envelope = parse_success_envelope(parsed_body, response.headers)
        if envelope is None:
            raise APIError(
                "Response was not a valid NombaOne envelope",
                status_code=response.status_code,
                code="SYSTEM_INTERNAL_ERROR",
                request_id=response.headers.get("x-request-id"),
            )
        obj = cast_to.model_validate(envelope.data)
        attach_response(obj, self._response_info(response, envelope.request_id))
        return obj

    def _parse_page(
        self,
        response: httpx.Response,
        parsed_body: Any,
        item_cast: type[ModelT],
    ) -> tuple[list[ModelT], Pagination, ResponseInfo]:
        envelope = parse_success_envelope(parsed_body, response.headers)
        if envelope is None or not isinstance(envelope.data, list):
            raise APIError(
                "Response was not a valid NombaOne list envelope",
                status_code=response.status_code,
                code="SYSTEM_INTERNAL_ERROR",
                request_id=response.headers.get("x-request-id"),
            )
        info = self._response_info(response, envelope.request_id)
        items = [item_cast.model_validate(entry) for entry in envelope.data]
        for item in items:
            attach_response(item, info)
        raw_pagination = envelope.pagination or {**_EMPTY_PAGINATION, "limit": len(items)}
        return items, Pagination.model_validate(raw_pagination), info

    def _raw_data(self, response: httpx.Response, parsed_body: Any) -> Any:
        """Return the envelope's ``data`` untouched (for non-model responses)."""
        envelope = parse_success_envelope(parsed_body, response.headers)
        if envelope is None:
            raise APIError(
                "Response was not a valid NombaOne envelope",
                status_code=response.status_code,
                code="SYSTEM_INTERNAL_ERROR",
                request_id=response.headers.get("x-request-id"),
            )
        return envelope.data


class Nombaone(BaseClient):
    """The synchronous NombaOne API client.

    The host is derived from your key prefix — ``nbo_sandbox_…`` talks to the
    sandbox, ``nbo_live_…`` to live. Server-side only; there is no publishable
    key to leak.

    ::

        import os
        from nombaone import Nombaone

        nombaone = Nombaone(os.environ["NOMBAONE_API_KEY"])
        customer = nombaone.customers.retrieve("nbo000000000001cus")

    Usable as a context manager to close the underlying HTTP pool::

        with Nombaone(key) as nombaone:
            ...
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: Optional[str] = None,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        default_headers: Optional[Mapping[str, str]] = None,
        http_client: Optional[httpx.Client] = None,
    ) -> None:
        super().__init__(
            api_key,
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
            default_headers=default_headers,
        )
        self._owns_client = http_client is None
        self._http_client = http_client or httpx.Client(timeout=timeout)

        #: Customers — the people and businesses you bill.
        self.customers = Customers(self)
        #: Plans — your catalog (prices nest under ``plans.prices``).
        self.plans = Plans(self)
        #: Prices — immutable amounts and cadences.
        self.prices = Prices(self)
        #: Subscriptions — the core billing object.
        self.subscriptions = Subscriptions(self)
        #: Invoices — what billing cycles produced (read + void).
        self.invoices = Invoices(self)
        #: Coupons — reusable discount rules.
        self.coupons = Coupons(self)
        #: Payment methods — cards, mandates, virtual accounts.
        self.payment_methods = PaymentMethods(self)
        #: Direct-debit mandates (async NIBSS consent).
        self.mandates = Mandates(self)
        #: Settlements, refunds, payouts, escrow.
        self.settlements = Settlements(self)
        #: Webhook endpoint management (REST). To verify deliveries, see ``webhooks``.
        self.webhook_endpoints = WebhookEndpoints(self)
        #: The domain-event log — your reconciliation backstop.
        self.events = Events(self)
        #: Organization settings + billing/dunning policy.
        self.organization = Organization(self)
        #: Billing KPIs computed from the ledger.
        self.metrics = Metrics(self)
        #: Sandbox-only simulation instruments (test clock, test methods, webhook simulate).
        self.sandbox = Sandbox(self)
        #: Verify + parse incoming webhook deliveries (crypto helper, no API calls).
        self.webhooks = Webhooks()

    def _send(self, prep: PreparedRequest) -> tuple[httpx.Response, Any]:
        """Run the retry loop; return ``(response, parsed_body)`` or raise."""
        for attempt in range(prep.max_retries + 1):
            try:
                response = self._http_client.request(
                    prep.method,
                    prep.url,
                    headers=prep.headers,
                    content=prep.content,
                    params=prep.params,
                    timeout=prep.timeout,
                )
            except httpx.TimeoutException as exc:
                if attempt >= prep.max_retries:
                    raise APITimeoutError(
                        f"Request to {prep.method} {prep.path} timed out after {prep.timeout}s."
                    ) from exc
                time.sleep(full_jitter_backoff(attempt))
                continue
            except httpx.RequestError as exc:
                if attempt >= prep.max_retries:
                    raise APIConnectionError("Request failed to reach the NombaOne API.") from exc
                time.sleep(full_jitter_backoff(attempt))
                continue

            parsed_body = self._safe_json(response)
            if response.is_success:
                return response, parsed_body

            error = APIError.from_response(response.status_code, parsed_body, response.headers)
            if attempt < prep.max_retries and _is_retryable_status(
                response.status_code, error.code
            ):
                retry_after = parse_retry_after(response.headers)
                time.sleep(retry_after if retry_after is not None else full_jitter_backoff(attempt))
                continue
            raise error

        raise AssertionError("retry loop exited without result")  # pragma: no cover

    def _request(
        self,
        method: str,
        path: str,
        *,
        cast_to: type[ModelT],
        body: Optional[Mapping[str, Any]] = None,
        query: Optional[Mapping[str, Any]] = None,
        options: Optional[RequestOptions] = None,
    ) -> ModelT:
        response, parsed_body = self._send(self._prepare(method, path, body, query, options))
        return self._process(response, parsed_body, cast_to)

    def _request_page(
        self,
        method: str,
        path: str,
        *,
        item_cast: type[ModelT],
        query: Optional[Mapping[str, Any]] = None,
        options: Optional[RequestOptions] = None,
    ) -> SyncPage[ModelT]:
        response, parsed_body = self._send(self._prepare(method, path, None, query, options))
        items, pagination, info = self._parse_page(response, parsed_body, item_cast)

        def fetch_next(cursor: str) -> SyncPage[ModelT]:
            next_query = dict(query or {})
            next_query["cursor"] = cursor
            return self._request_page(
                method, path, item_cast=item_cast, query=next_query, options=options
            )

        return SyncPage(
            data=items, pagination=pagination, response_info=info, fetch_next=fetch_next
        )

    def _request_raw(
        self,
        method: str,
        path: str,
        *,
        query: Optional[Mapping[str, Any]] = None,
        options: Optional[RequestOptions] = None,
    ) -> Any:
        """Send a request and return the raw envelope ``data`` (no model cast)."""
        response, parsed_body = self._send(self._prepare(method, path, None, query, options))
        return self._raw_data(response, parsed_body)

    def close(self) -> None:
        """Close the underlying HTTP connection pool (if the SDK owns it)."""
        if self._owns_client:
            self._http_client.close()

    def __enter__(self) -> Nombaone:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


class AsyncNombaone(BaseClient):
    """The asynchronous NombaOne API client — the async twin of :class:`Nombaone`.

    ::

        import os
        from nombaone import AsyncNombaone

        async with AsyncNombaone(os.environ["NOMBAONE_API_KEY"]) as nombaone:
            customer = await nombaone.customers.retrieve("nbo000000000001cus")

    An in-flight ``await`` cancelled by the caller (``asyncio.CancelledError``)
    is never retried — a cancellation is a decision, not a fault.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: Optional[str] = None,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        default_headers: Optional[Mapping[str, str]] = None,
        http_client: Optional[httpx.AsyncClient] = None,
    ) -> None:
        super().__init__(
            api_key,
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
            default_headers=default_headers,
        )
        self._owns_client = http_client is None
        self._http_client = http_client or httpx.AsyncClient(timeout=timeout)

        #: Customers — the people and businesses you bill.
        self.customers = AsyncCustomers(self)
        #: Plans — your catalog (prices nest under ``plans.prices``).
        self.plans = AsyncPlans(self)
        #: Prices — immutable amounts and cadences.
        self.prices = AsyncPrices(self)
        #: Subscriptions — the core billing object.
        self.subscriptions = AsyncSubscriptions(self)
        #: Invoices — what billing cycles produced (read + void).
        self.invoices = AsyncInvoices(self)
        #: Coupons — reusable discount rules.
        self.coupons = AsyncCoupons(self)
        #: Payment methods — cards, mandates, virtual accounts.
        self.payment_methods = AsyncPaymentMethods(self)
        #: Direct-debit mandates (async NIBSS consent).
        self.mandates = AsyncMandates(self)
        #: Settlements, refunds, payouts, escrow.
        self.settlements = AsyncSettlements(self)
        #: Webhook endpoint management (REST). To verify deliveries, see ``webhooks``.
        self.webhook_endpoints = AsyncWebhookEndpoints(self)
        #: The domain-event log — your reconciliation backstop.
        self.events = AsyncEvents(self)
        #: Organization settings + billing/dunning policy.
        self.organization = AsyncOrganization(self)
        #: Billing KPIs computed from the ledger.
        self.metrics = AsyncMetrics(self)
        #: Sandbox-only simulation instruments.
        self.sandbox = AsyncSandbox(self)
        #: Verify + parse incoming webhook deliveries (crypto helper, no API calls).
        self.webhooks = Webhooks()

    async def _send(self, prep: PreparedRequest) -> tuple[httpx.Response, Any]:
        """Run the retry loop; return ``(response, parsed_body)`` or raise."""
        for attempt in range(prep.max_retries + 1):
            try:
                response = await self._http_client.request(
                    prep.method,
                    prep.url,
                    headers=prep.headers,
                    content=prep.content,
                    params=prep.params,
                    timeout=prep.timeout,
                )
            except httpx.TimeoutException as exc:
                if attempt >= prep.max_retries:
                    raise APITimeoutError(
                        f"Request to {prep.method} {prep.path} timed out after {prep.timeout}s."
                    ) from exc
                await asyncio.sleep(full_jitter_backoff(attempt))
                continue
            except httpx.RequestError as exc:
                if attempt >= prep.max_retries:
                    raise APIConnectionError("Request failed to reach the NombaOne API.") from exc
                await asyncio.sleep(full_jitter_backoff(attempt))
                continue

            parsed_body = self._safe_json(response)
            if response.is_success:
                return response, parsed_body

            error = APIError.from_response(response.status_code, parsed_body, response.headers)
            if attempt < prep.max_retries and _is_retryable_status(
                response.status_code, error.code
            ):
                retry_after = parse_retry_after(response.headers)
                await asyncio.sleep(
                    retry_after if retry_after is not None else full_jitter_backoff(attempt)
                )
                continue
            raise error

        raise AssertionError("retry loop exited without result")  # pragma: no cover

    async def _request(
        self,
        method: str,
        path: str,
        *,
        cast_to: type[ModelT],
        body: Optional[Mapping[str, Any]] = None,
        query: Optional[Mapping[str, Any]] = None,
        options: Optional[RequestOptions] = None,
    ) -> ModelT:
        response, parsed_body = await self._send(self._prepare(method, path, body, query, options))
        return self._process(response, parsed_body, cast_to)

    async def _request_page(
        self,
        method: str,
        path: str,
        *,
        item_cast: type[ModelT],
        query: Optional[Mapping[str, Any]] = None,
        options: Optional[RequestOptions] = None,
    ) -> AsyncPage[ModelT]:
        response, parsed_body = await self._send(self._prepare(method, path, None, query, options))
        items, pagination, info = self._parse_page(response, parsed_body, item_cast)

        async def fetch_next(cursor: str) -> AsyncPage[ModelT]:
            next_query = dict(query or {})
            next_query["cursor"] = cursor
            return await self._request_page(
                method, path, item_cast=item_cast, query=next_query, options=options
            )

        return AsyncPage(
            data=items, pagination=pagination, response_info=info, fetch_next=fetch_next
        )

    async def _request_raw(
        self,
        method: str,
        path: str,
        *,
        query: Optional[Mapping[str, Any]] = None,
        options: Optional[RequestOptions] = None,
    ) -> Any:
        """Send a request and return the raw envelope ``data`` (no model cast)."""
        response, parsed_body = await self._send(self._prepare(method, path, None, query, options))
        return self._raw_data(response, parsed_body)

    async def aclose(self) -> None:
        """Close the underlying HTTP connection pool (if the SDK owns it)."""
        if self._owns_client:
            await self._http_client.aclose()

    async def __aenter__(self) -> AsyncNombaone:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.aclose()
