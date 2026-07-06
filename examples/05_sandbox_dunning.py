"""Sandbox dunning rehearsal: make a failed charge happen, then read recovery state.

    export NOMBAONE_API_KEY=nbo_sandbox_…
    python examples/05_sandbox_dunning.py

The sandbox runs the real billing engine. A ``decline_insufficient_funds`` card
plus a trial (so the first charge is deferred) lets us drive the subscription
into dunning with the test clock, then inspect ``graceAccessUntil`` — the field
that tells you "not yet", not "no".
"""

import secrets

from nombaone import Nombaone

nombaone = Nombaone()
uid = secrets.token_hex(4)

plan = nombaone.plans.create(name=f"Dunning {uid}")
price = nombaone.plans.prices.create(plan.id, unit_amount_in_kobo=250_000, interval="month")
customer = nombaone.customers.create(email=f"dun+{uid}@example.com", name="Ada")

# A card that declines the way a thin balance does.
method = nombaone.sandbox.create_payment_method(
    customer_id=customer.id, behavior="decline_insufficient_funds"
)

# Trial defers the first charge, so the subscription starts cleanly.
sub = nombaone.subscriptions.create(
    customer_id=customer.id,
    price_id=price.id,
    payment_method_id=method.id,
    trial_days=14,
)
print(f"subscription {sub.id}  status={sub.status}")

# Advance the clock: the first real cycle bills and the declining card fails.
result = nombaone.sandbox.advance_cycle(sub.id)
print(
    f"advance-cycle outcome={result.outcome}  invoice={result.invoice.id} "
    f"status={result.invoice.status}"
)

# Read where the subscription stands in recovery — honor grace before cutting off.
dunning = nombaone.subscriptions.dunning.retrieve(sub.id)
print(
    f"dunning status={dunning.status}  attempts_used={dunning.attempts_used}"
    f"/{dunning.max_attempts}  grace_access_until={dunning.grace_access_until}"
)

nombaone.close()
