"""Wire tests for payment-methods, mandates, settlements, webhook-endpoints,
events, organization, metrics, and sandbox (incl. the live-key local guard)."""

from __future__ import annotations

import httpx
import pytest

from nombaone import (
    AdvanceCycleResult,
    AsyncNombaone,
    BillingMetrics,
    BillingSettings,
    CheckoutSetup,
    EventCatalogEntry,
    MandateSetup,
    Nombaone,
    NombaoneError,
    PaymentMethod,
    Payout,
    RotatedWebhookSecret,
    TenantSettings,
    VirtualAccount,
    WebhookDelivery,
    WebhookEndpointWithSecret,
)

from . import fixtures as fx
from .helpers import MockAPI, collect, make_client, maybe_await

both = pytest.mark.parametrize("is_async", [False, True], ids=["sync", "async"])


# --------------------------------------------------------------------------- #
# Payment methods
# --------------------------------------------------------------------------- #


@both
async def test_payment_methods_setup(is_async: bool) -> None:
    mock = MockAPI().ok(fx.CHECKOUT_SETUP)
    async with make_client(is_async, mock) as client:
        setup = await maybe_await(
            client.payment_methods.setup(
                customer_ref="nbo000000000001cus",
                amount_in_kobo=5_000,
                callback_url="https://example.com/return",
            )
        )
    assert (mock.last.method, mock.last.path) == ("POST", "/v1/payment-methods/setup")
    assert mock.last.body == {
        "customerRef": "nbo000000000001cus",
        "amountInKobo": 5_000,
        "callbackUrl": "https://example.com/return",
    }
    assert isinstance(setup, CheckoutSetup)
    assert setup.checkout_link.startswith("https://")


@both
async def test_payment_methods_virtual_account(is_async: bool) -> None:
    mock = MockAPI().ok(fx.VIRTUAL_ACCOUNT)
    async with make_client(is_async, mock) as client:
        va = await maybe_await(
            client.payment_methods.create_virtual_account(customer_ref="nbo000000000001cus")
        )
    assert mock.last.path == "/v1/payment-methods/virtual-account"
    assert mock.last.body == {"customerRef": "nbo000000000001cus"}
    assert isinstance(va, VirtualAccount)
    assert va.account_number == "1234567890"


@both
async def test_payment_methods_list_default_remove(is_async: bool) -> None:
    mock = MockAPI()
    mock.ok([fx.PAYMENT_METHOD], pagination={"limit": 20, "hasMore": False, "nextCursor": None})
    mock.ok(fx.PAYMENT_METHOD).ok(fx.PAYMENT_METHOD)
    async with make_client(is_async, mock) as client:
        page = await maybe_await(client.payment_methods.list(customer_ref="nbo000000000001cus"))
        await collect(page)
        assert mock.requests[-1].query == {"customerRef": "nbo000000000001cus"}

        await maybe_await(client.payment_methods.set_default("nbo000000000001pmt"))
        assert mock.requests[-1].method == "POST"
        assert mock.requests[-1].path == "/v1/payment-methods/nbo000000000001pmt/default"

        await maybe_await(client.payment_methods.remove("nbo000000000001pmt"))
    assert mock.requests[-1].method == "DELETE"
    assert mock.requests[-1].path == "/v1/payment-methods/nbo000000000001pmt"


# --------------------------------------------------------------------------- #
# Mandates
# --------------------------------------------------------------------------- #


@both
async def test_mandates_create(is_async: bool) -> None:
    mock = MockAPI().ok(fx.MANDATE_SETUP)
    async with make_client(is_async, mock) as client:
        mandate = await maybe_await(
            client.mandates.create(
                customer_ref="nbo000000000001cus",
                customer_account_number="0123456789",
                bank_code="058",
                customer_name="Ada Lovelace",
                customer_account_name="Ada Lovelace",
                customer_phone_number="+2348012345678",
                customer_address="1 Marina, Lagos",
                narration="Acme Pro subscription",
                max_amount_in_kobo=500_000,
            )
        )
    assert (mock.last.method, mock.last.path) == ("POST", "/v1/mandates")
    assert mock.last.body == {
        "customerRef": "nbo000000000001cus",
        "customerAccountNumber": "0123456789",
        "bankCode": "058",
        "customerName": "Ada Lovelace",
        "customerAccountName": "Ada Lovelace",
        "customerPhoneNumber": "+2348012345678",
        "customerAddress": "1 Marina, Lagos",
        "narration": "Acme Pro subscription",
        "maxAmountInKobo": 500_000,
    }
    assert isinstance(mandate, MandateSetup)
    assert mandate.status == "consent_pending"
    assert mock.last.headers.get("idempotency-key")  # money-shaped POST


@both
async def test_mandates_retrieve_returns_payment_method(is_async: bool) -> None:
    # GET /mandates/{id} returns a PaymentMethod, not a mandate object.
    mock = MockAPI().ok(fx.PAYMENT_METHOD)
    async with make_client(is_async, mock) as client:
        result = await maybe_await(client.mandates.retrieve("nbo000000000001pmt"))
    assert mock.last.path == "/v1/mandates/nbo000000000001pmt"
    assert isinstance(result, PaymentMethod)


# --------------------------------------------------------------------------- #
# Settlements
# --------------------------------------------------------------------------- #


@both
async def test_settlements_escrow_beats_id_route(is_async: bool) -> None:
    # /settlements/escrow must not be mistaken for /settlements/{id}.
    mock = MockAPI().ok(fx.ESCROW)
    async with make_client(is_async, mock) as client:
        escrow = await maybe_await(client.settlements.retrieve_escrow())
    assert mock.last.path == "/v1/settlements/escrow"
    assert escrow.available_in_kobo == 1_000_000


@both
async def test_settlements_refund_and_payout(is_async: bool) -> None:
    mock = MockAPI().ok(fx.REFUND).ok(fx.PAYOUT)
    async with make_client(is_async, mock) as client:
        await maybe_await(client.settlements.refund("nbo000000000001stl", amount_in_kobo=245_000))
        assert mock.requests[-1].path == "/v1/settlements/nbo000000000001stl/refund"
        assert mock.requests[-1].body == {"amountInKobo": 245_000}

        payout = await maybe_await(
            client.settlements.create_payout(
                amount_in_kobo=5_000_000, bank_code="058", account_number="0123456789"
            )
        )
    assert mock.requests[-1].path == "/v1/settlements/payout"
    assert mock.requests[-1].body == {
        "amountInKobo": 5_000_000,
        "bankCode": "058",
        "accountNumber": "0123456789",
    }
    assert isinstance(payout, Payout)


# --------------------------------------------------------------------------- #
# Webhook endpoints (+ deliveries)
# --------------------------------------------------------------------------- #


@both
async def test_webhook_endpoints_create_returns_secret_once(is_async: bool) -> None:
    mock = MockAPI().ok(fx.WEBHOOK_ENDPOINT_WITH_SECRET)
    async with make_client(is_async, mock) as client:
        endpoint = await maybe_await(
            client.webhook_endpoints.create(
                url="https://example.com/nombaone/webhooks",
                enabled_events=["invoice.paid"],
            )
        )
    assert (mock.last.method, mock.last.path) == ("POST", "/v1/webhooks")
    assert mock.last.body == {
        "url": "https://example.com/nombaone/webhooks",
        "enabledEvents": ["invoice.paid"],
    }
    assert isinstance(endpoint, WebhookEndpointWithSecret)
    assert endpoint.signing_secret.startswith("nbo_whsec_")


@both
async def test_webhook_endpoints_rotate_secret(is_async: bool) -> None:
    mock = MockAPI().ok(fx.ROTATED_SECRET)
    async with make_client(is_async, mock) as client:
        rotated = await maybe_await(client.webhook_endpoints.rotate_secret("nbo000000000001whk"))
    assert mock.last.method == "POST"
    assert mock.last.path == "/v1/webhooks/nbo000000000001whk/rotate-secret"
    assert isinstance(rotated, RotatedWebhookSecret)


@both
async def test_webhook_deliveries_list_retrieve_replay(is_async: bool) -> None:
    mock = MockAPI()
    mock.ok([fx.WEBHOOK_DELIVERY], pagination={"limit": 20, "hasMore": False, "nextCursor": None})
    mock.ok(fx.WEBHOOK_DELIVERY).ok(fx.WEBHOOK_DELIVERY)
    async with make_client(is_async, mock) as client:
        page = await maybe_await(
            client.webhook_endpoints.deliveries.list("nbo000000000001whk", status="dead")
        )
        await collect(page)
        assert mock.requests[-1].path == "/v1/webhooks/nbo000000000001whk/deliveries"
        assert mock.requests[-1].query == {"status": "dead"}

        await maybe_await(
            client.webhook_endpoints.deliveries.retrieve("nbo000000000001whk", "nbo000000000001whd")
        )
        assert (
            mock.requests[-1].path
            == "/v1/webhooks/nbo000000000001whk/deliveries/nbo000000000001whd"
        )

        replayed = await maybe_await(
            client.webhook_endpoints.deliveries.replay("nbo000000000001whk", "nbo000000000001whd")
        )
    assert mock.requests[-1].method == "POST"
    assert (
        mock.requests[-1].path
        == "/v1/webhooks/nbo000000000001whk/deliveries/nbo000000000001whd/replay"
    )
    assert isinstance(replayed, WebhookDelivery)


# --------------------------------------------------------------------------- #
# Events
# --------------------------------------------------------------------------- #


@both
async def test_events_list_retrieve_catalog(is_async: bool) -> None:
    mock = MockAPI()
    mock.ok([fx.DOMAIN_EVENT], pagination={"limit": 20, "hasMore": False, "nextCursor": None})
    mock.ok(fx.DOMAIN_EVENT)
    mock.ok(fx.EVENT_CATALOG)
    async with make_client(is_async, mock) as client:
        page = await maybe_await(client.events.list(type="invoice.paid"))
        await collect(page)
        assert mock.requests[-1].path == "/v1/events"
        assert mock.requests[-1].query == {"type": "invoice.paid"}

        await maybe_await(client.events.retrieve("nbo000000000001evt"))
        assert mock.requests[-1].path == "/v1/events/nbo000000000001evt"

        catalog = await maybe_await(client.events.catalog())
    assert mock.requests[-1].path == "/v1/events/catalog"
    assert isinstance(catalog, dict)
    assert isinstance(catalog["invoice.paid"], EventCatalogEntry)
    assert catalog["invoice.paid"].payload == ["reference"]


# --------------------------------------------------------------------------- #
# Organization (+ billing) and metrics
# --------------------------------------------------------------------------- #


@both
async def test_organization_retrieve_and_update(is_async: bool) -> None:
    mock = MockAPI().ok(fx.TENANT_SETTINGS).ok(fx.TENANT_SETTINGS)
    async with make_client(is_async, mock) as client:
        settings = await maybe_await(client.organization.retrieve())
        assert mock.requests[-1].method == "GET"
        assert mock.requests[-1].path == "/v1/organization"
        assert isinstance(settings, TenantSettings)
        assert settings.billing.platform_fee.bps == 150

        await maybe_await(client.organization.update(settlement_mode="collect_then_payout"))
    assert mock.requests[-1].method == "PUT"
    assert mock.requests[-1].body == {"settlementMode": "collect_then_payout"}


@both
async def test_organization_billing_retrieve_and_update(is_async: bool) -> None:
    mock = MockAPI().ok(fx.BILLING_SETTINGS).ok(fx.BILLING_SETTINGS)
    async with make_client(is_async, mock) as client:
        policy = await maybe_await(client.organization.billing.retrieve())
        assert mock.requests[-1].path == "/v1/organization/billing"
        assert isinstance(policy, BillingSettings)
        assert policy.dunning_max_attempts == 4

        await maybe_await(
            client.organization.billing.update(payday_bias_enabled=True, payday_days=[25, 28, 30])
        )
    assert mock.requests[-1].method == "PUT"
    assert mock.requests[-1].path == "/v1/organization/billing"
    assert mock.requests[-1].body == {"paydayBiasEnabled": True, "paydayDays": [25, 28, 30]}


@both
async def test_metrics_billing_window(is_async: bool) -> None:
    mock = MockAPI().ok(fx.BILLING_METRICS)
    async with make_client(is_async, mock) as client:
        metrics = await maybe_await(
            client.metrics.billing(from_="2026-06-01T00:00:00Z", to="2026-07-01T00:00:00Z")
        )
    assert mock.last.path == "/v1/metrics/billing"
    assert mock.last.query == {"from": "2026-06-01T00:00:00Z", "to": "2026-07-01T00:00:00Z"}
    assert isinstance(metrics, BillingMetrics)
    assert metrics.mrr_in_kobo == 5_000_000
    assert metrics.dunning_funnel.succeeded == 2


# --------------------------------------------------------------------------- #
# Sandbox (+ live-key local guard)
# --------------------------------------------------------------------------- #


@both
async def test_sandbox_methods(is_async: bool) -> None:
    mock = MockAPI().ok(fx.PAYMENT_METHOD).ok(fx.ADVANCE_CYCLE).ok(fx.WEBHOOK_SIMULATION)
    async with make_client(is_async, mock) as client:
        await maybe_await(
            client.sandbox.create_payment_method(
                customer_id="nbo000000000001cus", behavior="decline_insufficient_funds"
            )
        )
        assert mock.requests[-1].path == "/v1/sandbox/payment-methods"
        assert mock.requests[-1].body == {
            "customerId": "nbo000000000001cus",
            "behavior": "decline_insufficient_funds",
        }

        result = await maybe_await(client.sandbox.advance_cycle("nbo000000000001sub"))
        assert (
            mock.requests[-1].path == "/v1/sandbox/subscriptions/nbo000000000001sub/advance-cycle"
        )
        assert isinstance(result, AdvanceCycleResult)
        assert result.invoice.amount_due_in_kobo == 250_000

        await maybe_await(client.sandbox.simulate_webhook(type="invoice.payment_failed"))
    assert mock.requests[-1].path == "/v1/sandbox/webhooks/simulate"
    assert mock.requests[-1].body == {"type": "invoice.payment_failed"}


async def test_sandbox_rejects_live_key_before_any_network_call() -> None:
    # Sync live client: sandbox call raises locally, no request is made.
    mock = MockAPI()
    client = Nombaone("nbo_live_secret", http_client=httpx.Client(transport=mock.transport()))
    with pytest.raises(NombaoneError, match="nbo_sandbox_"):
        client.sandbox.advance_cycle("nbo000000000001sub")
    client.close()
    assert len(mock.requests) == 0

    # Async live client: same guard.
    amock = MockAPI()
    aclient = AsyncNombaone(
        "nbo_live_secret", http_client=httpx.AsyncClient(transport=amock.transport())
    )
    with pytest.raises(NombaoneError, match="nbo_sandbox_"):
        await aclient.sandbox.simulate_webhook(type="invoice.paid")
    await aclient.aclose()
    assert len(amock.requests) == 0
