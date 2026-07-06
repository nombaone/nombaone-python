"""Subscription lifecycle: create, change (prorate), pause, resume, cancel.

export NOMBAONE_API_KEY=nbo_sandbox_…
python examples/03_subscription_lifecycle.py
"""

import secrets

from nombaone import Nombaone

nombaone = Nombaone()
uid = secrets.token_hex(4)

plan = nombaone.plans.create(name=f"Lifecycle {uid}")
small = nombaone.plans.prices.create(plan.id, unit_amount_in_kobo=250_000, interval="month")
large = nombaone.plans.prices.create(plan.id, unit_amount_in_kobo=500_000, interval="month")
customer = nombaone.customers.create(email=f"life+{uid}@example.com", name="Ada")
method = nombaone.sandbox.create_payment_method(customer_id=customer.id)

sub = nombaone.subscriptions.create(
    customer_id=customer.id, price_id=small.id, payment_method_id=method.id
)
print(f"created   {sub.id}  status={sub.status}")

# Upgrade mid-cycle — prorated by default.
sub = nombaone.subscriptions.change(sub.id, price_id=large.id)
print(f"changed   price → {large.id}  status={sub.status}")

sub = nombaone.subscriptions.pause(sub.id)
print(f"paused    status={sub.status}")

sub = nombaone.subscriptions.resume(sub.id)
print(f"resumed   status={sub.status}")

sub = nombaone.subscriptions.cancel(sub.id, mode="at_period_end")
print(f"canceling cancel_at_period_end={sub.cancel_at_period_end}  status={sub.status}")

nombaone.close()
