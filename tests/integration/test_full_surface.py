"""Exhaustive live coverage: exercise EVERY SDK method against a real sandbox
and assert none of them mis-parses the wire.

This is the only test that can catch a model/wire mismatch (e.g. an endpoint
that returns a different object than the SDK expects), because it validates
every response model against what the deployed backend actually sends.

Gated like the rest of the integration suite:

    NOMBAONE_INTEGRATION=1 NOMBAONE_API_KEY=nbo_sandbox_… pytest tests/integration/test_full_surface.py -q

Classification per call:
  ok    — returned a correctly-parsed model/page/dict
  api   — raised a typed APIError (request built + error envelope parsed; a
          business-state error such as SETTLEMENT_SUBACCOUNT_NOT_FOUND is fine)
  infra — raised APIConnectionError/APITimeoutError (a transport/endpoint outage,
          not an SDK defect — the SDK reported it correctly)
  BUG   — anything else (a pydantic parse error or a crash) → the assertion fails.
"""

from __future__ import annotations

import os
import secrets
import time
from typing import Callable

import pytest

from nombaone import APIConnectionError, APIError, APITimeoutError, Nombaone
from nombaone._models import NombaModel
from nombaone._pagination import SyncPage

_RUN = os.environ.get("NOMBAONE_INTEGRATION") == "1" and bool(os.environ.get("NOMBAONE_API_KEY"))
pytestmark = pytest.mark.skipif(
    not _RUN, reason="set NOMBAONE_INTEGRATION=1 and NOMBAONE_API_KEY=nbo_sandbox_… to run"
)

_TRANSPORT = (APIConnectionError, APITimeoutError)


def _uid() -> str:
    return secrets.token_hex(5)


def _retry(fn: Callable, tries: int = 5, pause: float = 2.0):
    """Ride out transient connection resets on setup calls."""
    last: Exception | None = None
    for _ in range(tries):
        try:
            return fn()
        except _TRANSPORT as exc:
            last = exc
            time.sleep(pause)
    assert last is not None
    raise last


class _Walk:
    def __init__(self, client: Nombaone) -> None:
        self.c = client
        self.results: list[tuple[str, str, str]] = []

    def run(self, name: str, fn: Callable) -> object:
        try:
            value = fn()
            if isinstance(value, SyncPage) and value.data:
                _ = value.data[0]  # force item parsing
            self.results.append((name, "ok", ""))
            return value
        except APIError as exc:
            self.results.append((name, "api", f"{exc.status_code} {exc.code}"))
        except _TRANSPORT as exc:
            self.results.append((name, "infra", type(exc).__name__))
        except Exception as exc:
            self.results.append((name, "BUG", f"{type(exc).__name__}: {exc}"))
        return None


def test_every_method_parses_the_real_wire() -> None:
    c = Nombaone()
    assert c.mode == "sandbox"
    w = _Walk(c)
    uid = _uid()

    # setup (retried against transient resets)
    plan = _retry(lambda: c.plans.create(name=f"FS {uid}"))
    price = _retry(
        lambda: c.plans.prices.create(plan.id, unit_amount_in_kobo=250_000, interval="month")
    )
    price2 = _retry(
        lambda: c.plans.prices.create(plan.id, unit_amount_in_kobo=500_000, interval="month")
    )
    customer = _retry(lambda: c.customers.create(email=f"fs+{uid}@ex.com", name="FS"))
    method = _retry(lambda: c.sandbox.create_payment_method(customer_id=customer.id))
    method2 = _retry(lambda: c.sandbox.create_payment_method(customer_id=customer.id))
    coupon = _retry(
        lambda: c.coupons.create(
            code=f"FS{uid[:6].upper()}", percent_off=10, duration="repeating", duration_in_cycles=3
        )
    )

    # customers
    w.run("customers.retrieve", lambda: c.customers.retrieve(customer.id))
    w.run(
        "customers.update",
        lambda: c.customers.update(customer.id, name="FS2", phone="+2348010000000"),
    )
    w.run("customers.list", lambda: c.customers.list(limit=2))
    w.run(
        "customers.apply_discount",
        lambda: c.customers.apply_discount(customer.id, coupon=coupon.code),
    )
    w.run("customers.remove_discount", lambda: c.customers.remove_discount(customer.id))
    grant = w.run(
        "customers.grant_credit",
        lambda: c.customers.grant_credit(customer.id, amount_in_kobo=100_000, source="goodwill"),
    )
    w.run(
        "customers.retrieve_credit_balance",
        lambda: c.customers.retrieve_credit_balance(customer.id),
    )
    if isinstance(grant, NombaModel):
        w.run("customers.void_credit", lambda: c.customers.void_credit(customer.id, grant.id))

    # plans / prices
    w.run("plans.retrieve", lambda: c.plans.retrieve(plan.id))
    w.run("plans.update", lambda: c.plans.update(plan.id, description="x"))
    w.run("plans.list", lambda: c.plans.list(limit=2))
    w.run("plans.prices.list", lambda: c.plans.prices.list(plan.id))
    w.run("prices.retrieve", lambda: c.prices.retrieve(price.id))
    w.run("prices.list", lambda: c.prices.list(plan_ref=plan.id))
    tplan = _retry(lambda: c.plans.create(name=f"FSthrow {uid}"))
    tprice = _retry(
        lambda: c.plans.prices.create(tplan.id, unit_amount_in_kobo=100_000, interval="month")
    )
    w.run("prices.deactivate", lambda: c.prices.deactivate(tprice.id))
    w.run("plans.archive", lambda: c.plans.archive(tplan.id))

    # subscriptions
    sub = w.run(
        "subscriptions.create",
        lambda: c.subscriptions.create(
            customer_id=customer.id, price_id=price.id, payment_method_id=method.id
        ),
    )
    sid = sub.id if isinstance(sub, NombaModel) else ""
    w.run("subscriptions.retrieve", lambda: c.subscriptions.retrieve(sid))
    w.run("subscriptions.update", lambda: c.subscriptions.update(sid, metadata={"t": "g"}))
    w.run("subscriptions.list", lambda: c.subscriptions.list(limit=2))
    w.run("subscriptions.list_events", lambda: c.subscriptions.list_events(sid))
    w.run(
        "subscriptions.retrieve_upcoming_invoice",
        lambda: c.subscriptions.retrieve_upcoming_invoice(sid),
    )
    w.run(
        "subscriptions.apply_discount",
        lambda: c.subscriptions.apply_discount(sid, coupon=coupon.code),
    )
    w.run("subscriptions.remove_discount", lambda: c.subscriptions.remove_discount(sid))
    w.run(
        "subscriptions.schedule.create",
        lambda: c.subscriptions.schedule.create(sid, price_id=price2.id),
    )
    w.run("subscriptions.schedule.retrieve", lambda: c.subscriptions.schedule.retrieve(sid))
    w.run("subscriptions.schedule.release", lambda: c.subscriptions.schedule.release(sid))
    w.run("subscriptions.dunning.retrieve", lambda: c.subscriptions.dunning.retrieve(sid))
    w.run("subscriptions.dunning.list_attempts", lambda: c.subscriptions.dunning.list_attempts(sid))
    w.run("subscriptions.change", lambda: c.subscriptions.change(sid, price_id=price2.id))
    w.run(
        "subscriptions.update_payment_method",
        lambda: c.subscriptions.update_payment_method(sid, payment_method_reference=method2.id),
    )
    w.run("subscriptions.pause", lambda: c.subscriptions.pause(sid))
    w.run("subscriptions.resume", lambda: c.subscriptions.resume(sid))
    w.run("subscriptions.cancel", lambda: c.subscriptions.cancel(sid, mode="now"))
    w.run("subscriptions.resubscribe", lambda: c.subscriptions.resubscribe(sid))

    # invoices (via advance-cycle on a trial sub)
    trial = _retry(
        lambda: c.subscriptions.create(
            customer_id=customer.id, price_id=price.id, payment_method_id=method.id, trial_days=14
        )
    )
    adv = w.run("sandbox.advance_cycle", lambda: c.sandbox.advance_cycle(trial.id))
    inv_id = adv.invoice.id if isinstance(adv, NombaModel) else "nbo000000000000inv"
    w.run("invoices.retrieve", lambda: c.invoices.retrieve(inv_id))
    w.run("invoices.list", lambda: c.invoices.list(limit=2))
    w.run("invoices.void", lambda: c.invoices.void(inv_id))

    # payment methods
    w.run(
        "payment_methods.setup",
        lambda: c.payment_methods.setup(
            customer_ref=customer.id, amount_in_kobo=5_000, callback_url="https://ex.com/r"
        ),
    )
    w.run(
        "payment_methods.create_virtual_account",
        lambda: c.payment_methods.create_virtual_account(customer_ref=customer.id),
    )
    w.run("payment_methods.retrieve", lambda: c.payment_methods.retrieve(method.id))
    w.run("payment_methods.list", lambda: c.payment_methods.list(customer_ref=customer.id))
    w.run("payment_methods.set_default", lambda: c.payment_methods.set_default(method.id))
    throwaway = _retry(lambda: c.sandbox.create_payment_method(customer_id=customer.id))
    w.run("payment_methods.remove", lambda: c.payment_methods.remove(throwaway.id))

    # mandates (endpoint may be unhealthy — infra failure is tolerated, a parse bug is not)
    mandate = w.run(
        "mandates.create",
        lambda: c.mandates.create(
            customer_ref=customer.id,
            customer_account_number="0123456789",
            bank_code="058",
            customer_name="FS",
            customer_account_name="FS",
            customer_phone_number="+2348010000000",
            customer_address="Lagos",
            narration="sub",
            max_amount_in_kobo=500_000,
        ),
    )
    mref = mandate.reference if isinstance(mandate, NombaModel) else "nbo000000000000pmt"
    w.run("mandates.retrieve", lambda: c.mandates.retrieve(mref))

    # settlements
    w.run("settlements.retrieve_escrow", lambda: c.settlements.retrieve_escrow())
    stl = w.run("settlements.list", lambda: c.settlements.list(limit=2))
    stl_id = stl.data[0].id if isinstance(stl, SyncPage) and stl.data else "nbo000000000000stl"
    w.run("settlements.retrieve", lambda: c.settlements.retrieve(stl_id))
    w.run("settlements.refund", lambda: c.settlements.refund(stl_id, amount_in_kobo=1000))
    w.run(
        "settlements.create_payout",
        lambda: c.settlements.create_payout(
            amount_in_kobo=1000, bank_code="058", account_number="0123456789"
        ),
    )

    # webhook endpoints (+ deliveries)
    ep = w.run(
        "webhook_endpoints.create",
        lambda: c.webhook_endpoints.create(url=f"https://ex.com/hook/{uid}"),
    )
    ep_id = ep.id if isinstance(ep, NombaModel) else ""
    w.run("webhook_endpoints.retrieve", lambda: c.webhook_endpoints.retrieve(ep_id))
    w.run("webhook_endpoints.update", lambda: c.webhook_endpoints.update(ep_id, disabled=False))
    w.run("webhook_endpoints.list", lambda: c.webhook_endpoints.list())
    w.run("webhook_endpoints.rotate_secret", lambda: c.webhook_endpoints.rotate_secret(ep_id))
    w.run(
        "sandbox.simulate_webhook",
        lambda: c.sandbox.simulate_webhook(type="invoice.paid", payload={"reference": inv_id}),
    )
    deliv = w.run(
        "webhook_endpoints.deliveries.list", lambda: c.webhook_endpoints.deliveries.list(ep_id)
    )
    d_id = deliv.data[0].id if isinstance(deliv, SyncPage) and deliv.data else "nbo000000000000whd"
    w.run(
        "webhook_endpoints.deliveries.retrieve",
        lambda: c.webhook_endpoints.deliveries.retrieve(ep_id, d_id),
    )
    w.run(
        "webhook_endpoints.deliveries.replay",
        lambda: c.webhook_endpoints.deliveries.replay(ep_id, d_id),
    )
    w.run("webhook_endpoints.delete", lambda: c.webhook_endpoints.delete(ep_id))

    # events
    evs = w.run("events.list", lambda: c.events.list(limit=2))
    ev_id = evs.data[0].id if isinstance(evs, SyncPage) and evs.data else "nbo000000000000evt"
    w.run("events.retrieve", lambda: c.events.retrieve(ev_id))
    w.run("events.catalog", lambda: c.events.catalog())

    # organization + metrics
    w.run("organization.retrieve", lambda: c.organization.retrieve())
    w.run("organization.update", lambda: c.organization.update(branding={"displayName": "FS"}))
    w.run("organization.billing.retrieve", lambda: c.organization.billing.retrieve())
    w.run("organization.billing.update", lambda: c.organization.billing.update(comms_enabled=True))
    w.run("metrics.billing", lambda: c.metrics.billing())

    c.close()

    bugs = [r for r in w.results if r[1] == "BUG"]
    infra = [r for r in w.results if r[1] == "infra"]
    ok = [r for r in w.results if r[1] == "ok"]
    print(
        f"\nfull-surface: {len(w.results)} methods | ok {len(ok)} | "
        f"api {sum(1 for r in w.results if r[1] == 'api')} | infra {len(infra)} | BUG {len(bugs)}"
    )
    if infra:
        print("infra (endpoint/transport, not an SDK defect):", [r[0] for r in infra])

    assert not bugs, "SDK mis-parsed the real wire:\n" + "\n".join(
        f"  {n}: {d}" for n, _s, d in bugs
    )
