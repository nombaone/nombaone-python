"""Wire tests for the customers namespace: method, path, body, and parsing.

Every test runs against both the sync and async client.
"""

from __future__ import annotations

import pytest

from nombaone import CreditBalance, CreditGrant, Customer, Discount

from .helpers import MockAPI, collect, make_client, maybe_await

both = pytest.mark.parametrize("is_async", [False, True], ids=["sync", "async"])

CID = "nbo000000000001cus"

CUSTOMER = {
    "domain": "customer",
    "id": CID,
    "email": "ada@example.com",
    "name": "Ada Lovelace",
    "phone": None,
    "metadata": {"crm_id": "crm_812"},
    "mode": "sandbox",
    "createdAt": "2026-07-05T10:00:00.000Z",
    "updatedAt": "2026-07-05T10:00:00.000Z",
}
GRANT = {
    "domain": "credit_grant",
    "id": "nbo000000000002crg",
    "customerId": CID,
    "amountInKobo": 250_000,
    "remainingInKobo": 250_000,
    "source": "goodwill",
    "sourceReference": None,
    "mode": "sandbox",
    "voidedAt": None,
    "createdAt": "2026-07-05T10:00:00.000Z",
}
BALANCE = {
    "domain": "credit_balance",
    "customerId": CID,
    "balanceInKobo": 250_000,
    "grants": [GRANT],
}
DISCOUNT = {
    "domain": "discount",
    "id": "nbo000000000003dsc",
    "couponId": "nbo000000000004cpn",
    "customerId": CID,
    "subscriptionId": None,
    "status": "active",
    "cyclesRemaining": None,
    "startAt": "2026-07-05T10:00:00.000Z",
    "endAt": None,
    "mode": "sandbox",
    "createdAt": "2026-07-05T10:00:00.000Z",
}


@both
async def test_create(is_async: bool) -> None:

    mock = MockAPI().ok(CUSTOMER)
    async with make_client(is_async, mock) as client:
        customer = await maybe_await(
            client.customers.create(
                email="ada@example.com", name="Ada Lovelace", metadata={"crm_id": "crm_812"}
            )
        )
    assert mock.last.method == "POST"
    assert mock.last.path == "/v1/customers"
    assert mock.last.body == {
        "email": "ada@example.com",
        "name": "Ada Lovelace",
        "metadata": {"crm_id": "crm_812"},
    }
    assert isinstance(customer, Customer)
    assert customer.id == CID
    assert customer.created_at == "2026-07-05T10:00:00.000Z"
    assert customer.metadata == {"crm_id": "crm_812"}
    assert customer.phone is None


@both
async def test_retrieve_url_encodes_id(is_async: bool) -> None:

    mock = MockAPI().ok(CUSTOMER)
    async with make_client(is_async, mock) as client:
        await maybe_await(client.customers.retrieve("cus/../weird id"))
    assert mock.last.method == "GET"
    assert mock.last.path == "/v1/customers/cus%2F..%2Fweird%20id"


@both
async def test_update_clears_phone_with_explicit_none(is_async: bool) -> None:

    mock = MockAPI().ok(CUSTOMER)
    async with make_client(is_async, mock) as client:
        await maybe_await(client.customers.update(CID, phone=None))
    assert mock.last.method == "PATCH"
    assert mock.last.path == f"/v1/customers/{CID}"
    assert mock.last.body == {"phone": None}  # explicit None kept to clear


@both
async def test_update_omits_untouched_fields(is_async: bool) -> None:

    mock = MockAPI().ok(CUSTOMER)
    async with make_client(is_async, mock) as client:
        await maybe_await(client.customers.update(CID, name="New Name"))
    assert mock.last.body == {"name": "New Name"}


@both
async def test_list_returns_page_of_customers(is_async: bool) -> None:

    mock = MockAPI().ok(
        [CUSTOMER],
        pagination={"limit": 20, "hasMore": False, "nextCursor": None},
    )
    async with make_client(is_async, mock) as client:
        page = await maybe_await(client.customers.list(email="ada@example.com"))
        items = await collect(page)
    assert mock.last.method == "GET"
    assert mock.last.path == "/v1/customers"
    assert mock.last.query == {"email": "ada@example.com"}
    assert all(isinstance(c, Customer) for c in items)
    assert items[0].email == "ada@example.com"


@both
async def test_apply_discount(is_async: bool) -> None:

    mock = MockAPI().ok(DISCOUNT)
    async with make_client(is_async, mock) as client:
        discount = await maybe_await(client.customers.apply_discount(CID, coupon="LAUNCH20"))
    assert mock.last.method == "POST"
    assert mock.last.path == f"/v1/customers/{CID}/discount"
    assert mock.last.body == {"coupon": "LAUNCH20"}
    assert isinstance(discount, Discount)
    assert discount.coupon_id == "nbo000000000004cpn"


@both
async def test_remove_discount(is_async: bool) -> None:

    mock = MockAPI().ok(DISCOUNT)
    async with make_client(is_async, mock) as client:
        await maybe_await(client.customers.remove_discount(CID))
    assert mock.last.method == "DELETE"
    assert mock.last.path == f"/v1/customers/{CID}/discount"


@both
async def test_grant_credit_sends_kobo_and_parses_grant(is_async: bool) -> None:

    mock = MockAPI().ok(GRANT)
    async with make_client(is_async, mock) as client:
        grant = await maybe_await(
            client.customers.grant_credit(CID, amount_in_kobo=250_000, source="goodwill")
        )
    assert mock.last.method == "POST"
    assert mock.last.path == f"/v1/customers/{CID}/credit"
    assert mock.last.body == {"amountInKobo": 250_000, "source": "goodwill"}
    assert isinstance(grant, CreditGrant)
    assert grant.amount_in_kobo == 250_000
    assert isinstance(grant.amount_in_kobo, int)
    # A POST carries an idempotency key automatically.
    assert mock.last.headers.get("idempotency-key")


@both
async def test_retrieve_credit_balance_parses_nested_grants(is_async: bool) -> None:

    mock = MockAPI().ok(BALANCE)
    async with make_client(is_async, mock) as client:
        balance = await maybe_await(client.customers.retrieve_credit_balance(CID))
    assert mock.last.method == "GET"
    assert mock.last.path == f"/v1/customers/{CID}/credit"
    assert isinstance(balance, CreditBalance)
    assert balance.balance_in_kobo == 250_000
    assert len(balance.grants) == 1
    assert isinstance(balance.grants[0], CreditGrant)
    assert balance.grants[0].remaining_in_kobo == 250_000


@both
async def test_void_credit(is_async: bool) -> None:

    mock = MockAPI().ok(GRANT)
    async with make_client(is_async, mock) as client:
        await maybe_await(client.customers.void_credit(CID, "nbo000000000002crg"))
    assert mock.last.method == "DELETE"
    assert mock.last.path == f"/v1/customers/{CID}/credit/nbo000000000002crg"
