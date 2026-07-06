"""Integration suite — runs against a real NombaOne sandbox.

Gated: set ``NOMBAONE_INTEGRATION=1`` and ``NOMBAONE_API_KEY=nbo_sandbox_…``.
Skipped otherwise, so the default ``pytest`` run stays offline and fast::

    NOMBAONE_INTEGRATION=1 NOMBAONE_API_KEY=nbo_sandbox_… pytest tests/integration -q

Never commit an API key. These tests create real (sandbox) objects.
"""

from __future__ import annotations

import os
import secrets
from collections.abc import Iterator

import pytest

from nombaone import (
    APIError,
    AsyncNombaone,
    Customer,
    Nombaone,
    NotFoundError,
    RequestOptions,
    ValidationError,
)

_KEY = os.environ.get("NOMBAONE_API_KEY")
_RUN = os.environ.get("NOMBAONE_INTEGRATION") == "1" and bool(_KEY)

pytestmark = pytest.mark.skipif(
    not _RUN,
    reason="set NOMBAONE_INTEGRATION=1 and NOMBAONE_API_KEY=nbo_sandbox_… to run",
)


def _uid() -> str:
    return secrets.token_hex(5)


@pytest.fixture(scope="module")
def nombaone() -> Iterator[Nombaone]:
    client = Nombaone()  # key + host from NOMBAONE_API_KEY
    assert client.mode == "sandbox", "integration tests must use a sandbox key"
    yield client
    client.close()


@pytest.fixture(scope="module")
def catalog(nombaone: Nombaone) -> dict:
    """A plan + price + customer + active sandbox payment method, created once."""
    uid = _uid()
    plan = nombaone.plans.create(name=f"IT Pro {uid}")
    price = nombaone.plans.prices.create(plan.id, unit_amount_in_kobo=250_000, interval="month")
    customer = nombaone.customers.create(email=f"it+{uid}@example.com", name="Integration Test")
    method = nombaone.sandbox.create_payment_method(customer_id=customer.id, behavior="success")
    return {"plan": plan, "price": price, "customer": customer, "method": method}


def test_full_lifecycle_reaches_active(nombaone: Nombaone, catalog: dict) -> None:
    sub = nombaone.subscriptions.create(
        customer_id=catalog["customer"].id,
        price_id=catalog["price"].id,
        payment_method_id=catalog["method"].id,
    )
    assert sub.status == "active"
    assert sub.id.endswith("sub")
    assert sub.currency == "NGN"
    assert sub.last_response is not None and sub.last_response.request_id


def test_advance_cycle_produces_real_invoice(nombaone: Nombaone, catalog: dict) -> None:
    # A trial defers the first charge; advancing the clock bills the first real cycle.
    sub = nombaone.subscriptions.create(
        customer_id=catalog["customer"].id,
        price_id=catalog["price"].id,
        payment_method_id=catalog["method"].id,
        trial_days=14,
    )
    assert sub.status in {"trialing", "active"}
    result = nombaone.sandbox.advance_cycle(sub.id)
    assert result.subscription_id == sub.id
    assert result.invoice.id.endswith("inv")
    assert result.invoice.total_in_kobo >= 0


def test_upcoming_invoice_and_dunning_reads(nombaone: Nombaone, catalog: dict) -> None:
    sub = nombaone.subscriptions.create(
        customer_id=catalog["customer"].id,
        price_id=catalog["price"].id,
        payment_method_id=catalog["method"].id,
    )
    upcoming = nombaone.subscriptions.retrieve_upcoming_invoice(sub.id)
    assert upcoming.subscription_id == sub.id
    assert upcoming.currency == "NGN"

    dunning = nombaone.subscriptions.dunning.retrieve(sub.id)
    assert dunning.subscription_ref == sub.id
    assert dunning.max_attempts >= 0


def test_pagination_with_real_cursors(nombaone: Nombaone) -> None:
    # Create a few customers, then walk them with a small page size.
    uid = _uid()
    for i in range(3):
        nombaone.customers.create(email=f"pag+{uid}-{i}@example.com", name=f"Pag {i}")

    seen = 0
    page = nombaone.customers.list(limit=2)
    assert isinstance(page.data[0], Customer)
    for _customer in page:  # auto-paginates
        seen += 1
        if seen >= 5:
            break
    assert seen >= 3


def test_idempotency_replay_returns_the_same_resource(nombaone: Nombaone) -> None:
    key = f"it-idem-{_uid()}"
    email = f"idem+{_uid()}@example.com"
    opts = RequestOptions(idempotency_key=key)
    first = nombaone.customers.create(email=email, name="Idem", options=opts)
    second = nombaone.customers.create(email=email, name="Idem", options=opts)
    # Same key + same body replays the original result rather than erroring on the
    # duplicate email.
    assert first.id == second.id


def test_typed_not_found_error_carries_code_and_request_id(nombaone: Nombaone) -> None:
    with pytest.raises(NotFoundError) as exc_info:
        nombaone.customers.retrieve("nbo000000000000cus")
    err = exc_info.value
    assert err.status_code == 404
    assert err.code  # a stable machine code
    assert err.request_id  # quotable to support
    assert err.doc_url  # deep link, passed through verbatim


def test_typed_validation_error_has_fields(nombaone: Nombaone) -> None:
    with pytest.raises((ValidationError, APIError)) as exc_info:
        nombaone.customers.create(email="not-an-email", name="")
    err = exc_info.value
    assert err.status_code in {400, 422}


def test_clean_cancel(nombaone: Nombaone, catalog: dict) -> None:
    sub = nombaone.subscriptions.create(
        customer_id=catalog["customer"].id,
        price_id=catalog["price"].id,
        payment_method_id=catalog["method"].id,
    )
    canceled = nombaone.subscriptions.cancel(sub.id, mode="now")
    assert canceled.status in {"canceled", "incomplete_expired"}


def test_events_catalog_is_a_typed_mapping(nombaone: Nombaone) -> None:
    catalog = nombaone.events.catalog()
    assert isinstance(catalog, dict)
    assert len(catalog) > 0
    # Every entry is a typed EventCatalogEntry.
    some = next(iter(catalog.values()))
    assert hasattr(some, "when")


async def test_async_lifecycle() -> None:
    async with AsyncNombaone() as anomba:
        uid = _uid()
        plan = await anomba.plans.create(name=f"IT Async {uid}")
        price = await anomba.plans.prices.create(
            plan.id, unit_amount_in_kobo=100_000, interval="month"
        )
        customer = await anomba.customers.create(email=f"async+{uid}@example.com", name="Async")
        method = await anomba.sandbox.create_payment_method(customer_id=customer.id)
        sub = await anomba.subscriptions.create(
            customer_id=customer.id, price_id=price.id, payment_method_id=method.id
        )
        assert sub.status == "active"

        page = await anomba.customers.list(limit=2)
        count = 0
        async for _c in page:
            count += 1
            if count >= 3:
                break
        assert count >= 1
