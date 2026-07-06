"""Quickstart: from a sandbox key to an active subscription in one script.

export NOMBAONE_API_KEY=nbo_sandbox_…
python examples/01_quickstart.py
"""

import secrets

from nombaone import Nombaone

nombaone = Nombaone()  # reads NOMBAONE_API_KEY; host derived from the key prefix
uid = secrets.token_hex(4)

plan = nombaone.plans.create(name=f"Pro {uid}")
price = nombaone.plans.prices.create(
    plan.id,
    unit_amount_in_kobo=250_000,  # ₦2,500.00 per month (integer kobo!)
    interval="month",
)
customer = nombaone.customers.create(email=f"ada+{uid}@example.com", name="Ada Lovelace")

# Sandbox: mint a deterministic test card, then subscribe.
method = nombaone.sandbox.create_payment_method(customer_id=customer.id)
subscription = nombaone.subscriptions.create(
    customer_id=customer.id,
    price_id=price.id,
    payment_method_id=method.id,
)

print(f"customer     {customer.id}  {customer.email}")
print(f"price        {price.id}  ₦{price.unit_amount_in_kobo / 100:,.2f}/{price.interval}")
print(f"subscription {subscription.id}  status = {subscription.status!r}")
print(f"request id   {subscription.last_response.request_id}")

nombaone.close()
