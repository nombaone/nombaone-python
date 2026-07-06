"""Wire tests for plans (+nested prices), prices, invoices, and coupons."""

from __future__ import annotations

import pytest

from nombaone import Coupon, Invoice, Plan, Price

from . import fixtures as fx
from .helpers import MockAPI, collect, make_client, maybe_await

both = pytest.mark.parametrize("is_async", [False, True], ids=["sync", "async"])


# --------------------------------------------------------------------------- #
# Plans (+ nested prices)
# --------------------------------------------------------------------------- #


@both
async def test_plans_create(is_async: bool) -> None:
    mock = MockAPI().ok(fx.PLAN)
    async with make_client(is_async, mock) as client:
        plan = await maybe_await(client.plans.create(name="Pro"))
    assert (mock.last.method, mock.last.path) == ("POST", "/v1/plans")
    assert mock.last.body == {"name": "Pro"}
    assert isinstance(plan, Plan)
    assert plan.status == "active"


@both
async def test_plans_update_clears_description(is_async: bool) -> None:
    mock = MockAPI().ok(fx.PLAN)
    async with make_client(is_async, mock) as client:
        await maybe_await(client.plans.update("nbo000000000001pln", description=None))
    assert mock.last.method == "PATCH"
    assert mock.last.path == "/v1/plans/nbo000000000001pln"
    assert mock.last.body == {"description": None}


@both
async def test_plans_list_status_filter(is_async: bool) -> None:
    mock = MockAPI().ok([fx.PLAN], pagination={"limit": 20, "hasMore": False, "nextCursor": None})
    async with make_client(is_async, mock) as client:
        page = await maybe_await(client.plans.list(status="active"))
        items = await collect(page)
    assert mock.last.path == "/v1/plans"
    assert mock.last.query == {"status": "active"}
    assert isinstance(items[0], Plan)


@both
async def test_plans_archive(is_async: bool) -> None:
    mock = MockAPI().ok(fx.PLAN)
    async with make_client(is_async, mock) as client:
        await maybe_await(client.plans.archive("nbo000000000001pln"))
    assert mock.last.method == "POST"
    assert mock.last.path == "/v1/plans/nbo000000000001pln/archive"
    assert mock.last.body == {}


@both
async def test_plans_prices_create_sends_kobo(is_async: bool) -> None:
    mock = MockAPI().ok(fx.PRICE)
    async with make_client(is_async, mock) as client:
        price = await maybe_await(
            client.plans.prices.create(
                "nbo000000000001pln", unit_amount_in_kobo=250_000, interval="month"
            )
        )
    assert mock.last.method == "POST"
    assert mock.last.path == "/v1/plans/nbo000000000001pln/prices"
    assert mock.last.body == {"unitAmountInKobo": 250_000, "interval": "month"}
    assert isinstance(price, Price)
    assert price.unit_amount_in_kobo == 250_000


@both
async def test_plans_prices_list(is_async: bool) -> None:
    mock = MockAPI().ok([fx.PRICE], pagination={"limit": 20, "hasMore": False, "nextCursor": None})
    async with make_client(is_async, mock) as client:
        page = await maybe_await(client.plans.prices.list("nbo000000000001pln"))
        await collect(page)
    assert mock.last.path == "/v1/plans/nbo000000000001pln/prices"


# --------------------------------------------------------------------------- #
# Prices
# --------------------------------------------------------------------------- #


@both
async def test_prices_retrieve(is_async: bool) -> None:
    mock = MockAPI().ok(fx.PRICE)
    async with make_client(is_async, mock) as client:
        price = await maybe_await(client.prices.retrieve("nbo000000000001prc"))
    assert mock.last.path == "/v1/prices/nbo000000000001prc"
    assert price.interval == "month"


@both
async def test_prices_list_uses_plan_ref_filter(is_async: bool) -> None:
    # Filter name is the wire-law `planRef`, not `planId`.
    mock = MockAPI().ok([fx.PRICE], pagination={"limit": 20, "hasMore": False, "nextCursor": None})
    async with make_client(is_async, mock) as client:
        page = await maybe_await(client.prices.list(plan_ref="nbo000000000001pln", active=True))
        await collect(page)
    assert mock.last.path == "/v1/prices"
    assert mock.last.query == {"planRef": "nbo000000000001pln", "active": "true"}


@both
async def test_prices_deactivate(is_async: bool) -> None:
    mock = MockAPI().ok(fx.PRICE)
    async with make_client(is_async, mock) as client:
        await maybe_await(client.prices.deactivate("nbo000000000001prc"))
    assert mock.last.method == "POST"
    assert mock.last.path == "/v1/prices/nbo000000000001prc/deactivate"
    assert mock.last.body == {}


# --------------------------------------------------------------------------- #
# Invoices
# --------------------------------------------------------------------------- #


@both
async def test_invoices_retrieve_parses_line_items(is_async: bool) -> None:
    mock = MockAPI().ok(fx.INVOICE)
    async with make_client(is_async, mock) as client:
        invoice = await maybe_await(client.invoices.retrieve("nbo000000000001inv"))
    assert mock.last.path == "/v1/invoices/nbo000000000001inv"
    assert isinstance(invoice, Invoice)
    assert invoice.amount_due_in_kobo == 250_000
    assert invoice.line_items[0].amount_in_kobo == 250_000


@both
async def test_invoices_list_filters(is_async: bool) -> None:
    mock = MockAPI().ok(
        [fx.INVOICE], pagination={"limit": 20, "hasMore": False, "nextCursor": None}
    )
    async with make_client(is_async, mock) as client:
        page = await maybe_await(
            client.invoices.list(status="open", customer_id="nbo000000000001cus")
        )
        await collect(page)
    assert mock.last.path == "/v1/invoices"
    assert mock.last.query == {"status": "open", "customerId": "nbo000000000001cus"}


@both
async def test_invoices_void(is_async: bool) -> None:
    mock = MockAPI().ok(fx.INVOICE)
    async with make_client(is_async, mock) as client:
        await maybe_await(client.invoices.void("nbo000000000001inv", comment="duplicate"))
    assert mock.last.method == "POST"
    assert mock.last.path == "/v1/invoices/nbo000000000001inv/void"
    assert mock.last.body == {"comment": "duplicate"}


# --------------------------------------------------------------------------- #
# Coupons
# --------------------------------------------------------------------------- #


@both
async def test_coupons_create(is_async: bool) -> None:
    mock = MockAPI().ok(fx.COUPON)
    async with make_client(is_async, mock) as client:
        coupon = await maybe_await(
            client.coupons.create(
                code="LAUNCH20", percent_off=20, duration="repeating", duration_in_cycles=3
            )
        )
    assert mock.last.method == "POST"
    assert mock.last.path == "/v1/coupons"
    assert mock.last.body == {
        "code": "LAUNCH20",
        "duration": "repeating",
        "percentOff": 20,
        "durationInCycles": 3,
    }
    assert isinstance(coupon, Coupon)
    assert coupon.percent_off == 20


@both
async def test_coupons_update(is_async: bool) -> None:
    mock = MockAPI().ok(fx.COUPON)
    async with make_client(is_async, mock) as client:
        await maybe_await(client.coupons.update("nbo000000000001cpn", max_redemptions=100))
    assert mock.last.method == "PATCH"
    assert mock.last.path == "/v1/coupons/nbo000000000001cpn"
    assert mock.last.body == {"maxRedemptions": 100}


@both
async def test_coupons_retrieve_and_list(is_async: bool) -> None:
    mock = MockAPI().ok(fx.COUPON)
    mock.ok([fx.COUPON], pagination={"limit": 20, "hasMore": False, "nextCursor": None})
    async with make_client(is_async, mock) as client:
        await maybe_await(client.coupons.retrieve("nbo000000000001cpn"))
        assert mock.last.path == "/v1/coupons/nbo000000000001cpn"
        page = await maybe_await(client.coupons.list(limit=10))
        await collect(page)
    assert mock.last.path == "/v1/coupons"
    assert mock.last.query == {"limit": "10"}
