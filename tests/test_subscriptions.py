"""Wire tests for the subscriptions namespace (+ schedule, + dunning)."""

from __future__ import annotations

import pytest

from nombaone import (
    DunningState,
    PaymentMethod,
    Subscription,
    SubscriptionScheduleObject,
    UpcomingInvoice,
)

from . import fixtures as fx
from .helpers import MockAPI, collect, make_client, maybe_await

both = pytest.mark.parametrize("is_async", [False, True], ids=["sync", "async"])

SID = "nbo000000000001sub"


@both
async def test_create(is_async: bool) -> None:
    mock = MockAPI().ok(fx.SUBSCRIPTION)
    async with make_client(is_async, mock) as client:
        sub = await maybe_await(
            client.subscriptions.create(
                customer_id="nbo000000000001cus",
                price_id="nbo000000000001prc",
                payment_method_id="nbo000000000001pmt",
            )
        )
    assert (mock.last.method, mock.last.path) == ("POST", "/v1/subscriptions")
    assert mock.last.body == {
        "customerId": "nbo000000000001cus",
        "priceId": "nbo000000000001prc",
        "paymentMethodId": "nbo000000000001pmt",
    }
    assert isinstance(sub, Subscription)
    assert sub.status == "active"
    assert sub.items[0].price_id == "nbo000000000001prc"
    # money-moving POST gets an idempotency key
    assert mock.last.headers.get("idempotency-key")


@both
async def test_update_metadata_only(is_async: bool) -> None:
    mock = MockAPI().ok(fx.SUBSCRIPTION)
    async with make_client(is_async, mock) as client:
        await maybe_await(client.subscriptions.update(SID, metadata={"tier": "gold"}))
    assert mock.last.method == "PATCH"
    assert mock.last.path == f"/v1/subscriptions/{SID}"
    assert mock.last.body == {"metadata": {"tier": "gold"}}


@both
async def test_list_and_list_events(is_async: bool) -> None:
    mock = MockAPI()
    mock.ok([fx.SUBSCRIPTION], pagination={"limit": 20, "hasMore": False, "nextCursor": None})
    mock.ok([fx.DOMAIN_EVENT], pagination={"limit": 20, "hasMore": False, "nextCursor": None})
    async with make_client(is_async, mock) as client:
        page = await maybe_await(client.subscriptions.list(status="active"))
        await collect(page)
        assert mock.last.path == "/v1/subscriptions"
        assert mock.last.query == {"status": "active"}

        events = await maybe_await(client.subscriptions.list_events(SID))
        drained = await collect(events)
    assert mock.last.path == f"/v1/subscriptions/{SID}/events"
    assert drained[0].type == "invoice.paid"


@both
async def test_pause_resume_cancel(is_async: bool) -> None:
    mock = MockAPI().ok(fx.SUBSCRIPTION).ok(fx.SUBSCRIPTION).ok(fx.SUBSCRIPTION)
    async with make_client(is_async, mock) as client:
        await maybe_await(client.subscriptions.pause(SID, max_days=30))
        assert mock.requests[-1].path == f"/v1/subscriptions/{SID}/pause"
        assert mock.requests[-1].body == {"maxDays": 30}

        await maybe_await(client.subscriptions.resume(SID))
        assert mock.requests[-1].path == f"/v1/subscriptions/{SID}/resume"
        assert mock.requests[-1].body == {}

        await maybe_await(client.subscriptions.cancel(SID, mode="at_period_end"))
    assert mock.requests[-1].path == f"/v1/subscriptions/{SID}/cancel"
    assert mock.requests[-1].body == {"mode": "at_period_end"}


@both
async def test_change_prorates(is_async: bool) -> None:
    mock = MockAPI().ok(fx.SUBSCRIPTION)
    async with make_client(is_async, mock) as client:
        await maybe_await(
            client.subscriptions.change(
                SID, price_id="nbo000000000002prc", proration_behavior="none"
            )
        )
    assert mock.last.method == "POST"
    assert mock.last.path == f"/v1/subscriptions/{SID}/change"
    assert mock.last.body == {"priceId": "nbo000000000002prc", "prorationBehavior": "none"}


@both
async def test_resubscribe_and_update_payment_method(is_async: bool) -> None:
    # update_payment_method returns the attached PaymentMethod (deployed reality),
    # not a Subscription (which the OpenAPI spec declares).
    mock = MockAPI().ok(fx.SUBSCRIPTION).ok(fx.PAYMENT_METHOD)
    async with make_client(is_async, mock) as client:
        await maybe_await(client.subscriptions.resubscribe(SID))
        assert mock.requests[-1].path == f"/v1/subscriptions/{SID}/resubscribe"
        assert mock.requests[-1].body == {}

        result = await maybe_await(
            client.subscriptions.update_payment_method(SID, checkout_token="tok_123")
        )
    assert mock.requests[-1].path == f"/v1/subscriptions/{SID}/payment-method"
    assert mock.requests[-1].body == {"checkoutToken": "tok_123"}
    assert isinstance(result, PaymentMethod)


@both
async def test_upcoming_invoice(is_async: bool) -> None:
    mock = MockAPI().ok(fx.UPCOMING_INVOICE)
    async with make_client(is_async, mock) as client:
        upcoming = await maybe_await(client.subscriptions.retrieve_upcoming_invoice(SID))
    assert mock.last.method == "GET"
    assert mock.last.path == f"/v1/subscriptions/{SID}/upcoming-invoice"
    assert isinstance(upcoming, UpcomingInvoice)
    assert upcoming.amount_due_in_kobo == 250_000


@both
async def test_apply_and_remove_discount(is_async: bool) -> None:
    mock = MockAPI().ok(fx.DISCOUNT).ok(fx.DISCOUNT)
    async with make_client(is_async, mock) as client:
        await maybe_await(client.subscriptions.apply_discount(SID, coupon="LAUNCH20"))
        assert mock.requests[-1].method == "POST"
        assert mock.requests[-1].path == f"/v1/subscriptions/{SID}/discount"
        assert mock.requests[-1].body == {"coupon": "LAUNCH20"}

        await maybe_await(client.subscriptions.remove_discount(SID))
    assert mock.requests[-1].method == "DELETE"
    assert mock.requests[-1].path == f"/v1/subscriptions/{SID}/discount"


@both
async def test_schedule_create_retrieve_release(is_async: bool) -> None:
    mock = MockAPI().ok(fx.SCHEDULE).ok(fx.SCHEDULE).ok(fx.SCHEDULE)
    async with make_client(is_async, mock) as client:
        schedule = await maybe_await(
            client.subscriptions.schedule.create(SID, price_id="nbo000000000002prc")
        )
        assert mock.requests[-1].method == "POST"
        assert mock.requests[-1].path == f"/v1/subscriptions/{SID}/schedule"
        assert mock.requests[-1].body == {"priceId": "nbo000000000002prc"}
        assert isinstance(schedule, SubscriptionScheduleObject)

        await maybe_await(client.subscriptions.schedule.retrieve(SID))
        assert mock.requests[-1].method == "GET"

        await maybe_await(client.subscriptions.schedule.release(SID))
    assert mock.requests[-1].method == "DELETE"
    assert mock.requests[-1].path == f"/v1/subscriptions/{SID}/schedule"


@both
async def test_dunning_retrieve_and_list_attempts(is_async: bool) -> None:
    mock = MockAPI().ok(fx.DUNNING_STATE)
    mock.ok([fx.DUNNING_ATTEMPT], pagination={"limit": 20, "hasMore": False, "nextCursor": None})
    async with make_client(is_async, mock) as client:
        state = await maybe_await(client.subscriptions.dunning.retrieve(SID))
        assert mock.requests[-1].path == f"/v1/subscriptions/{SID}/dunning"
        assert isinstance(state, DunningState)
        assert state.max_attempts == 4

        attempts = await maybe_await(client.subscriptions.dunning.list_attempts(SID))
        drained = await collect(attempts)
    assert mock.requests[-1].path == f"/v1/subscriptions/{SID}/dunning/attempts"
    assert drained[0].attempt_number == 1
