"""The drift alarm.

Every SDK method is exercised against a recording transport; each emitted
``METHOD /v1/path`` must exist in the committed OpenAPI snapshot
(``spec/openapi.json``), and every spec operation (minus the explicit exclusions)
must be emitted by some SDK method. Either direction failing names the route.

Refresh the snapshot from a running API with::

    curl -s <host>/v1/openapi.json -o spec/openapi.json
"""

from __future__ import annotations

import contextlib
import json
import pathlib
from typing import Callable, Optional

import httpx

from nombaone import Nombaone

_ROOT = pathlib.Path(__file__).resolve().parent.parent
_SPEC = json.loads((_ROOT / "spec" / "openapi.json").read_text("utf-8"))

_HTTP_METHODS = {"get", "post", "patch", "put", "delete"}

# Routes intentionally NOT in the SDK surface.
EXCLUDED = {
    "get /v1/health",  # infra liveness, not a billing call
    "get /v1/openapi.json",  # the spec itself
    "post /v1/examples",  # deletable reference scaffold
    "get /v1/examples",
    "get /v1/examples/{id}",
}


class _SpecOp:
    __slots__ = ("key", "method", "segments")

    def __init__(self, method: str, path: str) -> None:
        self.method = method
        self.segments = [s for s in path.split("/") if s]
        self.key = f"{method} {path}"


_SPEC_OPS: list[_SpecOp] = [
    _SpecOp(method, path)
    for path, item in _SPEC["paths"].items()
    for method in item
    if method in _HTTP_METHODS
]


def _match_spec_op(method: str, url_path: str) -> Optional[_SpecOp]:
    """Most-specific structural match: ``{param}`` matches any segment; literals win ties."""
    segments = [s for s in url_path.split("/") if s]
    best: Optional[_SpecOp] = None
    best_literals = -1
    for op in _SPEC_OPS:
        if op.method != method or len(op.segments) != len(segments):
            continue
        literals = 0
        ok = True
        for spec_seg, seg in zip(op.segments, segments):
            if spec_seg.startswith("{"):
                continue
            if spec_seg != seg:
                ok = False
                break
            literals += 1
        if ok and literals > best_literals:
            best = op
            best_literals = literals
    return best


ID = "nbo000000000001xxx"
GRANT = "nbo000000000002crg"
DELIVERY = "nbo000000000003whd"

# One entry per SDK method — the complete public surface.
EXERCISES: list[Callable[[Nombaone], object]] = [
    # customers
    lambda c: c.customers.create(email="a@b.co", name="A"),
    lambda c: c.customers.retrieve(ID),
    lambda c: c.customers.update(ID, name="B"),
    lambda c: c.customers.list(),
    lambda c: c.customers.apply_discount(ID, coupon="X"),
    lambda c: c.customers.remove_discount(ID),
    lambda c: c.customers.grant_credit(ID, amount_in_kobo=100),
    lambda c: c.customers.retrieve_credit_balance(ID),
    lambda c: c.customers.void_credit(ID, GRANT),
    # plans (+ nested prices)
    lambda c: c.plans.create(name="Pro"),
    lambda c: c.plans.retrieve(ID),
    lambda c: c.plans.update(ID, name="Pro2"),
    lambda c: c.plans.list(),
    lambda c: c.plans.archive(ID),
    lambda c: c.plans.prices.create(ID, unit_amount_in_kobo=100, interval="month"),
    lambda c: c.plans.prices.list(ID),
    # prices
    lambda c: c.prices.retrieve(ID),
    lambda c: c.prices.list(),
    lambda c: c.prices.deactivate(ID),
    # subscriptions
    lambda c: c.subscriptions.create(customer_id=ID, price_id=ID, payment_method_id=ID),
    lambda c: c.subscriptions.retrieve(ID),
    lambda c: c.subscriptions.update(ID, metadata={}),
    lambda c: c.subscriptions.list(),
    lambda c: c.subscriptions.list_events(ID),
    lambda c: c.subscriptions.pause(ID),
    lambda c: c.subscriptions.resume(ID),
    lambda c: c.subscriptions.cancel(ID),
    lambda c: c.subscriptions.resubscribe(ID),
    lambda c: c.subscriptions.change(ID, price_id=ID),
    lambda c: c.subscriptions.update_payment_method(ID, checkout_token="t"),
    lambda c: c.subscriptions.retrieve_upcoming_invoice(ID),
    lambda c: c.subscriptions.apply_discount(ID, coupon="X"),
    lambda c: c.subscriptions.remove_discount(ID),
    lambda c: c.subscriptions.schedule.create(ID, price_id=ID),
    lambda c: c.subscriptions.schedule.retrieve(ID),
    lambda c: c.subscriptions.schedule.release(ID),
    lambda c: c.subscriptions.dunning.retrieve(ID),
    lambda c: c.subscriptions.dunning.list_attempts(ID),
    # invoices
    lambda c: c.invoices.retrieve(ID),
    lambda c: c.invoices.list(),
    lambda c: c.invoices.void(ID),
    # coupons
    lambda c: c.coupons.create(code="X", percent_off=10, duration="once"),
    lambda c: c.coupons.retrieve(ID),
    lambda c: c.coupons.update(ID, max_redemptions=5),
    lambda c: c.coupons.list(),
    # payment methods
    lambda c: c.payment_methods.setup(
        customer_ref=ID, amount_in_kobo=100, callback_url="https://x.co"
    ),
    lambda c: c.payment_methods.create_virtual_account(customer_ref=ID),
    lambda c: c.payment_methods.retrieve(ID),
    lambda c: c.payment_methods.list(),
    lambda c: c.payment_methods.set_default(ID),
    lambda c: c.payment_methods.remove(ID),
    # mandates
    lambda c: c.mandates.create(
        customer_ref=ID,
        customer_account_number="0123456789",
        bank_code="058",
        customer_name="A",
        customer_account_name="A",
        customer_phone_number="+234",
        customer_address="Lagos",
        narration="sub",
        max_amount_in_kobo=100,
    ),
    lambda c: c.mandates.retrieve(ID),
    # settlements
    lambda c: c.settlements.retrieve(ID),
    lambda c: c.settlements.list(),
    lambda c: c.settlements.retrieve_escrow(),
    lambda c: c.settlements.refund(ID),
    lambda c: c.settlements.create_payout(amount_in_kobo=100, bank_code="058", account_number="01"),
    # webhook endpoints (+ deliveries)
    lambda c: c.webhook_endpoints.create(url="https://x.co/h"),
    lambda c: c.webhook_endpoints.retrieve(ID),
    lambda c: c.webhook_endpoints.update(ID, disabled=True),
    lambda c: c.webhook_endpoints.list(),
    lambda c: c.webhook_endpoints.delete(ID),
    lambda c: c.webhook_endpoints.rotate_secret(ID),
    lambda c: c.webhook_endpoints.deliveries.list(ID),
    lambda c: c.webhook_endpoints.deliveries.retrieve(ID, DELIVERY),
    lambda c: c.webhook_endpoints.deliveries.replay(ID, DELIVERY),
    # events
    lambda c: c.events.list(),
    lambda c: c.events.retrieve(ID),
    lambda c: c.events.catalog(),
    # organization
    lambda c: c.organization.retrieve(),
    lambda c: c.organization.update(settlement_mode="split_at_collection"),
    lambda c: c.organization.billing.retrieve(),
    lambda c: c.organization.billing.update(comms_enabled=True),
    # metrics
    lambda c: c.metrics.billing(),
    # sandbox
    lambda c: c.sandbox.create_payment_method(customer_id=ID),
    lambda c: c.sandbox.advance_cycle(ID),
    lambda c: c.sandbox.simulate_webhook(type="invoice.paid"),
]


def test_every_sdk_call_matches_spec_and_every_spec_op_is_covered() -> None:
    recorded: list[tuple] = []

    def handler(request: httpx.Request) -> httpx.Response:
        recorded.append((request.method.lower(), request.url.path))
        return httpx.Response(
            200,
            json={
                "success": True,
                "statusCode": 200,
                "data": [],
                "pagination": {"limit": 20, "hasMore": False, "nextCursor": None},
                "meta": {"requestId": "req_conformance"},
            },
        )

    client = Nombaone(
        "nbo_sandbox_conformance",
        base_url="http://api.test",
        max_retries=0,
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    # We only care that each method *emits* the right request; parsing the generic
    # response into a specific model may fail, and that is fine — the request was
    # already recorded by the transport before parsing.
    for exercise in EXERCISES:
        with contextlib.suppress(Exception):
            exercise(client)
    client.close()

    covered = set()
    unmatched = []
    for method, path in recorded:
        match = _match_spec_op(method, path)
        if match is None:
            unmatched.append(f"{method} {path}")
        else:
            covered.add(match.key)

    assert unmatched == [], f"SDK emitted routes that do not exist in the spec: {unmatched}"

    missing = sorted(op.key for op in _SPEC_OPS if op.key not in EXCLUDED and op.key not in covered)
    assert missing == [], f"spec operations with no SDK method exercising them: {missing}"

    # Belt-and-braces: every EXCLUDED entry must really exist in the spec, so a
    # renamed route can't silently hide behind the exclusion list.
    spec_keys = {op.key for op in _SPEC_OPS}
    for excluded in EXCLUDED:
        assert excluded in spec_keys, f"EXCLUDED entry no longer exists in spec: {excluded}"
