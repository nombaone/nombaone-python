# NombaOne Python SDK — Documentation Source Guide

> **Audience:** the agent writing the NombaOne docs/website. This is the complete,
> authoritative description of the published `nombaone` Python SDK — every concept,
> every namespace, every method, every model. It is generated from the shipped
> code, so signatures and endpoints are exact. Turn it into user-facing docs
> without leaving anything out.
>
> **Package:** `nombaone` on PyPI · **import:** `import nombaone` · **client:**
> `Nombaone` (sync) and `AsyncNombaone` (async) · repo `nombaone/nombaone-python`.

---

## 1. What it is

The official Python SDK for the NombaOne subscription-billing API — recurring
billing for Nigeria over card, direct-debit mandate, and bank transfer, with
dunning that recovers and a ledger that never loses a kobo. It exposes the entire
API 1:1 as typed methods, for both synchronous and asynchronous code.

- **Sync + async:** identical surface on `Nombaone` (blocking) and `AsyncNombaone`
  (awaitable). Every example below has both forms; only `await` differs.
- **Typed:** responses are `pydantic` v2 models with editor autocomplete;
  unknown/new fields are preserved, never dropped.
- **Server-side only:** keys are secret. There is no browser/mobile build.

## 2. Install & requirements

```bash
pip install nombaone
```

- Python **3.9+**. Runtime dependencies: `httpx` and `pydantic` v2 (installed
  automatically).
- Semantic versioning; the API itself is versioned at `/v1`.

## 3. Authentication & the client

Create a client with your secret API key. The key prefix decides the environment
and the host automatically:

- `nbo_sandbox_…` → sandbox host `https://sandbox.api.nombaone.xyz`
- `nbo_live_…` → live host `https://api.nombaone.xyz`

```python
import os
from nombaone import Nombaone

nombaone = Nombaone(os.environ["NOMBAONE_API_KEY"])   # or Nombaone("nbo_sandbox_…")
print(nombaone.mode)      # "sandbox" | "live"  (read-only, derived from the key)
print(nombaone.base_url)  # the resolved host
```

Async:

```python
import asyncio, os
from nombaone import AsyncNombaone

async def main():
    async with AsyncNombaone(os.environ["NOMBAONE_API_KEY"]) as nombaone:
        customer = await nombaone.customers.retrieve("nbo000000000001cus")

asyncio.run(main())
```

**Constructor options** (both clients):

| Option | Default | Meaning |
|---|---|---|
| `api_key` | `NOMBAONE_API_KEY` env | Secret key. Missing → raises `NombaoneError`. Unknown prefix + no `base_url` → raises. |
| `base_url` | derived from key | Override the host (e.g. a local stack). Always wins over the prefix. |
| `timeout` | `30.0` | Per-attempt timeout in **seconds** (not milliseconds). |
| `max_retries` | `2` | Automatic retries (3 attempts total). |
| `default_headers` | `None` | Extra headers on every request. |
| `http_client` | created for you | Inject an `httpx.Client` / `httpx.AsyncClient` (tests, proxies, custom transport). |

Lifecycle: `Nombaone` is a context manager (`with …:`) and has `.close()`;
`AsyncNombaone` is an async context manager (`async with …:`) and has `.aclose()`.

**Per-call options** — every method takes an optional last argument
`options: RequestOptions` to override behavior for one call:

```python
from nombaone import RequestOptions

nombaone.settlements.create_payout(
    amount_in_kobo=5_000_000, bank_code="058", account_number="0123456789",
    options=RequestOptions(idempotency_key="payout-42", timeout=60, max_retries=0),
)
```

`RequestOptions` fields: `idempotency_key` (str), `headers` (mapping; a `None`
value deletes a default header), `timeout` (seconds), `max_retries` (int; `0`
disables), `query` (extra query params).

## 4. Core conventions (document these prominently — they prevent real bugs)

- **Money is integer kobo.** `₦1.00 == 100`. Every money field/param ends in
  `_in_kobo` and is an `int`. `250_000` means ₦2,500 — **not** ₦250,000. Multiply
  naira by 100 exactly once, at the edge of your system. `currency` is always
  `"NGN"`. Never use floats for money.
- **snake_case attributes, camelCase on the wire.** You write `customer.created_at`,
  `price.unit_amount_in_kobo`; the API sends `createdAt`, `unitAmountInKobo`. The
  SDK maps both directions. In the reference below, each model field lists its wire
  name.
- **IDs are opaque strings** of the form `nbo{12 digits}{3-letter suffix}` (e.g.
  `nbo000000000001cus`). Never parse them; pass them back as received.
- **`mode`** on every resource is `"sandbox"` or `"live"`.
- **Timestamps** are ISO-8601 UTC strings (kept as strings).
- **Metadata** is free-form JSON (`dict[str, Any]`), not string-only.
- **Unset vs. null.** Optional arguments default to the sentinel `NOT_GIVEN` and
  are omitted from the request. Passing `None` explicitly is different — for the
  few nullable fields (e.g. customer `phone`, plan `description`) `None` **clears**
  the value on the server.
- **Response metadata.** Every returned object carries `obj.last_response` with
  `.request_id`, `.status_code`, `.headers`, and `.http_response` (the raw httpx
  response). Pages expose the same on `page.last_response`. Quote `request_id` to
  support.

## 5. Quickstart — key → active subscription (sandbox)

```python
import os
from nombaone import Nombaone

nombaone = Nombaone(os.environ["NOMBAONE_API_KEY"])  # a nbo_sandbox_… key

plan = nombaone.plans.create(name="Pro")
price = nombaone.plans.prices.create(plan.id, unit_amount_in_kobo=250_000, interval="month")
customer = nombaone.customers.create(email="ada@example.com", name="Ada Lovelace")

# Sandbox: mint a deterministic test payment method, then subscribe.
method = nombaone.sandbox.create_payment_method(customer_id=customer.id)
subscription = nombaone.subscriptions.create(
    customer_id=customer.id, price_id=price.id, payment_method_id=method.id,
)
print(subscription.status)  # "active"
```

## 6. Pagination

Every `list()` returns a page that works three ways. Sync uses `for`, async uses
`async for`; otherwise identical.

```python
# (a) One page + the cursor block:
page = nombaone.customers.list(limit=50)
page.data                    # list[Customer] on this page
page.pagination.has_more     # bool
page.pagination.next_cursor  # str | None
page.has_next_page()

# (b) Manual paging:
if page.has_next_page():
    page = page.next_page()  # same filters, next cursor

# (c) Auto-iterate every item across every page (cursors handled for you):
for customer in nombaone.customers.list(email="ada@example.com"):
    print(customer.email)
```

Async:

```python
page = await nombaone.customers.list(limit=50)   # await returns the first page
if page.has_next_page():
    page = await page.next_page()

async for customer in await nombaone.customers.list():
    print(customer.email)
```

Query params: `limit` (1–100, default 20) and `cursor` (opaque). Forward-only, no
total counts. Filters are preserved across pages.

## 7. Errors

Every failed call raises a typed exception carrying everything the API returned.
Branch on `err.code` (stable) or `isinstance` (HTTP class) — never on the message.

```python
from nombaone import NotFoundError, RateLimitError, ValidationError, NombaoneError

try:
    nombaone.subscriptions.create(customer_id=cid, price_id=pid)
except ValidationError as err:
    print(err.fields)       # {"paymentMethodId": ["..."]}
except RateLimitError as err:
    print(err.retry_after)  # seconds
except NotFoundError as err:
    print(err.code)         # e.g. "CUSTOMER_NOT_FOUND"
except NombaoneError as err:
    print(err)              # catch-all base
```

Every `APIError` exposes: `status_code`, `code`, `hint`, `doc_url`, `fields`
(on 422s), `request_id`. The `hint` is also included in `str(err)`, so the fix
prints with the failure.

**Exception hierarchy** (by HTTP status):

| Status | Class | Notes |
|---|---|---|
| — | `NombaoneError` | base of everything the SDK raises |
| 400 | `BadRequestError` | malformed request |
| 401 | `AuthenticationError` | missing/invalid/wrong-environment key |
| 403 | `PermissionDeniedError` | missing scope / foreign resource |
| 404 | `NotFoundError` | wrong id or wrong environment |
| 409 | `ConflictError` | state conflict, incl. idempotency reuse/in-progress |
| 422 | `ValidationError` | `err.fields` has per-field messages |
| 429 | `RateLimitError` | `retry_after`, `limit`, `remaining` |
| ≥500 | `ServerError` | safe to retry (the SDK already did) |
| — | `APIConnectionError` | transport failed to complete |
| — | `APITimeoutError` | one attempt exceeded its timeout (subclass of the above) |
| — | `WebhookVerificationError` | signature/timestamp verification failed |

The complete list of machine `code` values is in the appendix (`PUBLIC_ERROR_CODES`).

## 8. Idempotency & retries (the money-safety guarantees)

- The SDK auto-generates an `Idempotency-Key` for **every POST** and **reuses it
  across its own automatic retries**, so a network blip can never double-charge.
- Retries: on transport errors, timeouts, HTTP 408/429/5xx, and 409 only when the
  code is `IDEMPOTENCY_IN_PROGRESS`. Never on other 4xx. Default `max_retries=2`,
  full-jitter exponential backoff, honoring `Retry-After`.
- Override the key per call with `options=RequestOptions(idempotency_key=…)`.
- **Payout caveat (document loudly):** on `settlements.create_payout`, the
  idempotency key doubles as the payout's durable `merchantTxRef`. Always pass your
  own stable key so a retry from a *new process* can't create a second payout.

## 9. Webhooks

Verify signatures before trusting a delivery, then dedupe — delivery is
at-least-once. The helper needs no API key (receivers often hold only the signing
secret). Available as `nombaone.webhooks` or `from nombaone import webhooks`.

```python
from nombaone import webhooks   # or: nombaone.webhooks

# In your handler — feed the RAW request body (never re-serialize it):
event = webhooks.construct_event(
    payload=raw_body_bytes_or_str,
    signature_header=request.headers["x-nombaone-signature"],
    secret=os.environ["NOMBAONE_WEBHOOK_SECRET"],   # shown once at endpoint create/rotate
)
if already_processed(event.event.id):   # dedupe on the domain event id
    return 200
if event.type == "invoice.paid":
    unlock(event.data["reference"])
```

- **Signature format:** header `X-Nombaone-Signature: t=<unix>,v1=<hex>` where
  `v1 = HMAC_SHA256(secret, "{t}.{rawBody}")`. Verified in constant time; stale
  timestamps rejected (default tolerance **300s**, configurable via `tolerance=`).
  Multiple `v1=` values are accepted (secret rotation) — any match passes.
- **Raw body:** you MUST pass the exact bytes received. In Flask use
  `request.get_data()`; in Django `request.body`; in FastAPI `await request.body()`.
  Re-serializing JSON changes bytes and breaks the signature.
- **Dedupe on `event.event.id`** (the domain event id), which is stable across
  redeliveries.
- **Testing:** `webhooks.generate_test_header(payload=…, secret=…)` builds a valid
  signature so you can unit-test your handler.
- **Typed events:** `construct_event` returns a typed event; branch on
  `event.type`. The catalog is in the appendix.

## 10. Sandbox (test instruments)

`nombaone.sandbox.*` makes billing outcomes happen on demand. **Sandbox key only** —
these methods raise `NombaoneError` locally (before any network call) if the client
was built with a live key.

```python
method = nombaone.sandbox.create_payment_method(
    customer_id=customer.id, behavior="decline_insufficient_funds",
)
result = nombaone.sandbox.advance_cycle(subscription.id)   # the test clock
nombaone.sandbox.simulate_webhook(type="invoice.payment_failed")
```

Behaviors: `success` (default), `decline_insufficient_funds`, `decline_expired_card`,
`decline_do_not_honor`, `requires_otp`. Kinds: `card` (default), `mandate`.

## 11. Domain caveats to surface in docs

- **Mandates are asynchronous.** Creation returns `consent_pending`; the mandate
  activates only after the customer authorizes it with their bank. Listen for
  `payment_method.updated`; don't poll, don't charge early.
- **Bank transfer is a push rail.** `payment_methods.create_virtual_account` issues
  a NUBAN; collection completes when the transfer arrives and reconciles — never
  instantly final.
- **`past_due` is not canceled.** Read `subscriptions.dunning.retrieve()` and honor
  `grace_access_until` before cutting anyone off. Involuntary churn is
  `status="canceled"` + `cancellation_reason="involuntary"` (no `churned` status;
  there is a `subscription.churned` event).
- **Prices are immutable; plans archive, never delete.**
- **Filter-name inconsistencies are real and intentional** — mirror them:
  subscriptions/invoices filter by `customer_id`; payment-methods by `customer_ref`;
  prices by `plan_ref`.
- **Known spec-vs-runtime quirk:** `subscriptions.update_payment_method` returns a
  `PaymentMethod` (the attached method), though the OpenAPI spec labels it a
  `Subscription`. The SDK follows the runtime.
- **Invoice list `status` filter** accepts `draft|open|paid|void|uncollectible`
  (no `partially_paid`), though an `Invoice` object can carry `partially_paid`.

---

## 12. Complete API reference

Every namespace and method. Each method also accepts `options: RequestOptions`
(section 3). Async usage is identical with `await` (and `async for` on lists).


### `nombaone.customers`

Customers — the people and businesses you bill.

#### `customers.apply_discount(customer_id, coupon)` → `Discount`
`POST /v1/customers/{customer_id}/discount`


Apply a coupon to a customer.

The resulting discount shapes every future invoice for the customer until
it ends or is removed.

Args:
    coupon: A coupon id (``nbo…cpn``) or its code (e.g. ``LAUNCH20``).

Raises:
    NotFoundError: 404 ``COUPON_NOT_FOUND``.
    ConflictError: 409 ``COUPON_ALREADY_APPLIED``.

Example::

    discount = nombaone.customers.apply_discount(customer.id, coupon="LAUNCH20")

#### `customers.create(email, name, phone?, metadata?)` → `Customer`
`POST /v1/customers`


Create a customer.

Args:
    email: Unique per organization + environment (``CUSTOMER_EMAIL_TAKEN`` on reuse).
    name: The customer's display name.
    phone: Optional phone number.
    metadata: Arbitrary JSON annotations.

Raises:
    ValidationError: 422 ``CLIENT_VALIDATION_FAILED`` — see ``err.fields``.
    ConflictError: 409 ``CUSTOMER_EMAIL_TAKEN`` — reuse the existing customer instead.

Example::

    customer = nombaone.customers.create(
        email="ada@example.com",
        name="Ada Lovelace",
        metadata={"crm_id": "crm_812"},
    )
    print(customer.id)  # "nbo…cus"

#### `customers.grant_credit(customer_id, amount_in_kobo, source?, source_reference?, metadata?)` → `CreditGrant`
`POST /v1/customers/{customer_id}/credit`


Grant credit to a customer.

Credit is drawn down oldest-grant-first by future invoices **before** any
payment rail is charged. This moves money-shaped state, so the SDK sends an
``Idempotency-Key`` automatically (override it via
``options=RequestOptions(idempotency_key=…)`` to stay idempotent across
process restarts).

Args:
    amount_in_kobo: Amount to grant, **integer kobo** (``₦1.00 == 100``).
        ``250_000`` is ₦2,500 — not ₦250,000. Multiply naira by 100 exactly
        once, at the edge of your system.
    source: ``manual`` (default) or ``goodwill``.
    source_reference: Your own reference (support ticket, promo id, …).

Example::

    nombaone.customers.grant_credit(
        customer.id, amount_in_kobo=250_000, source="goodwill",
    )

#### `customers.list(email?, limit?, cursor?)` → `SyncPage[Customer]`
`GET /v1/customers`


List customers, newest first.

Iterate the returned page to walk every customer across every page.

Example::

    for customer in nombaone.customers.list():
        print(customer.email)  # pages are fetched for you

#### `customers.remove_discount(customer_id)` → `Discount`
`DELETE /v1/customers/{customer_id}/discount`


Remove the customer's active discount. Returns the ended discount.

#### `customers.retrieve(customer_id)` → `Customer`
`GET /v1/customers/{customer_id}`


Retrieve a customer by id.

Raises:
    NotFoundError: 404 ``CUSTOMER_NOT_FOUND`` — check the id and that your key
        matches the environment the customer was created in.

#### `customers.retrieve_credit_balance(customer_id)` → `CreditBalance`
`GET /v1/customers/{customer_id}/credit`


Retrieve the customer's credit balance and the grants behind it.

#### `customers.update(customer_id, name?, phone?, metadata?)` → `Customer`
`PATCH /v1/customers/{customer_id}`


Update a customer's mutable fields. At least one field is required.

Pass ``phone=None`` to clear the number; omitting it leaves it untouched.

Example::

    nombaone.customers.update(customer.id, phone="+2348012345678")

#### `customers.void_credit(customer_id, grant_id)` → `CreditGrant`
`DELETE /v1/customers/{customer_id}/credit/{grant_id}`


Void a credit grant — its remaining balance becomes unusable.

Consumed credit is untouched.

Raises:
    ConflictError: 409 ``CREDIT_GRANT_ALREADY_VOIDED``.

### `nombaone.plans`

Plans — your catalog.

#### `plans.archive(plan_id)` → `Plan`
`POST /v1/plans/{plan_id}/archive`


Archive a plan — it stops being subscribable but its history stays.

Raises:
    ConflictError: 409 ``PLAN_ALREADY_ARCHIVED``.
    ConflictError: 409 ``PLAN_HAS_ACTIVE_SUBSCRIBERS`` — migrate or cancel
        those subscriptions first.

#### `plans.create(name, description?, metadata?)` → `Plan`
`POST /v1/plans`


Create a plan.

Raises:
    ConflictError: 409 ``PLAN_NAME_TAKEN``.

Example::

    plan = nombaone.plans.create(name="Pro")

#### `plans.list(status?, limit?, cursor?)` → `SyncPage[Plan]`
`GET /v1/plans`


List plans, newest first. Filter by ``status`` (``active`` | ``archived``).

#### `plans.retrieve(plan_id)` → `Plan`
`GET /v1/plans/{plan_id}`


Retrieve a plan by id.

Raises:
    NotFoundError: 404 ``PLAN_NOT_FOUND``.

#### `plans.update(plan_id, name?, description?, metadata?)` → `Plan`
`PATCH /v1/plans/{plan_id}`


Update a plan's mutable fields. At least one field is required.

Pass ``description=None`` to clear it.

### `nombaone.plans.prices`

Prices nested under a plan (create/list); see ``nombaone.prices`` for reads.

#### `plans.prices.create(plan_id, unit_amount_in_kobo, interval, interval_count?, usage_type?, billing_scheme?, trial_period_days?, metadata?)` → `Price`
`POST /v1/plans/{plan_id}/prices`


Create a price under a plan. Prices are immutable once created.

Args:
    unit_amount_in_kobo: Amount per unit per interval, **integer kobo**
        (``₦1.00 == 100``). ``250_000`` is ₦2,500 — not ₦250,000.
    interval: ``day`` | ``week`` | ``month`` | ``year``.
    interval_count: Bill every N intervals (default ``1``).

Example::

    price = nombaone.plans.prices.create(
        plan.id, unit_amount_in_kobo=250_000, interval="month",
    )

#### `plans.prices.list(plan_id, limit?, cursor?)` → `SyncPage[Price]`
`GET /v1/plans/{plan_id}/prices`


List a plan's prices, newest first.

### `nombaone.prices`

Prices — read and deactivate. Create and list them under a plan via ``nombaone.plans.prices``.

#### `prices.deactivate(price_id)` → `Price`
`POST /v1/prices/{price_id}/deactivate`


Deactivate a price so no new subscriptions can be created against it.

Existing subscriptions are unaffected — prices are immutable history.

Raises:
    ConflictError: 409 ``PRICE_ALREADY_INACTIVE``.

#### `prices.list(plan_ref?, active?, limit?, cursor?)` → `SyncPage[Price]`
`GET /v1/prices`


List prices across all plans, newest first.

Args:
    plan_ref: Filter to one plan's prices (``nbo…pln``). (Wire filter name
        is ``planRef``, not ``planId``.)
    active: Filter by the active flag.

Example::

    page = nombaone.prices.list(plan_ref=plan.id, active=True)

#### `prices.retrieve(price_id)` → `Price`
`GET /v1/prices/{price_id}`


Retrieve a price by id.

Raises:
    NotFoundError: 404 ``PRICE_NOT_FOUND``.

### `nombaone.subscriptions`

Subscriptions — the core object.

#### `subscriptions.apply_discount(subscription_id, coupon)` → `Discount`
`POST /v1/subscriptions/{subscription_id}/discount`


Apply a coupon to this subscription only.

Args:
    coupon: A coupon id (``nbo…cpn``) or its code.

#### `subscriptions.cancel(subscription_id, mode?, comment?)` → `Subscription`
`POST /v1/subscriptions/{subscription_id}/cancel`


Cancel a subscription — immediately (default) or at period end.

Args:
    mode: ``now`` (default) | ``at_period_end`` (keeps access until the cycle closes).

Example::

    nombaone.subscriptions.cancel(subscription.id, mode="at_period_end")

#### `subscriptions.change(subscription_id, price_id?, quantity?, interval_switch?, proration_behavior?)` → `Subscription`
`POST /v1/subscriptions/{subscription_id}/change`


Change price or quantity mid-cycle, prorating by default.

Switching the billing interval mid-cycle is unsupported
(``PRORATION_INTERVAL_SWITCH_UNSUPPORTED``) — queue it with
:meth:`SubscriptionSchedules.create` instead. At least one of ``price_id``,
``quantity``, or ``interval_switch`` is required.

Args:
    proration_behavior: ``create_prorations`` (default) | ``none``.

Example::

    nombaone.subscriptions.change(subscription.id, price_id=bigger_price.id)

#### `subscriptions.create(customer_id, price_id, payment_method_id?, collection_method?, trial_days?, quantity?, metadata?)` → `Subscription`
`POST /v1/subscriptions`


Create a subscription.

This can move money (the first charge), so the SDK sends an
``Idempotency-Key`` automatically and reuses it across its own retries.

Args:
    customer_id: ``nbo…cus``.
    price_id: ``nbo…prc`` — subscriptions reference a price, not a plan.
    payment_method_id: Required for ``charge_automatically`` unless
        ``trial_days > 0`` (the first charge is deferred to trial end).
    collection_method: ``charge_automatically`` (default) | ``send_invoice``.

Raises:
    ValidationError: 422 — e.g. a missing payment method without a trial.
    ConflictError: 409 ``SUBSCRIPTION_PAYMENT_METHOD_REQUIRED``.

#### `subscriptions.list(customer_id?, status?, limit?, cursor?)` → `SyncPage[Subscription]`
`GET /v1/subscriptions`


List subscriptions, newest first.

#### `subscriptions.list_events(subscription_id, limit?, cursor?)` → `SyncPage[DomainEvent]`
`GET /v1/subscriptions/{subscription_id}/events`


The subscription's audit trail of domain events, newest first.

#### `subscriptions.pause(subscription_id, max_days?)` → `Subscription`
`POST /v1/subscriptions/{subscription_id}/pause`


Pause billing. The subscription keeps its place in the cycle and resumes cleanly.

Raises:
    ConflictError: 409 ``SUBSCRIPTION_ILLEGAL_TRANSITION``.

#### `subscriptions.remove_discount(subscription_id)` → `Discount`
`DELETE /v1/subscriptions/{subscription_id}/discount`


Remove the subscription's active discount. Returns the ended discount.

#### `subscriptions.resubscribe(subscription_id, price_id?, payment_method_id?)` → `Subscription`
`POST /v1/subscriptions/{subscription_id}/resubscribe`


Start a fresh subscription for a canceled one's customer.

Reuses the old price / payment method unless overridden. The subscription
must be in a terminal state.

Raises:
    ConflictError: 409 ``SUBSCRIPTION_NOT_TERMINAL``.

#### `subscriptions.resume(subscription_id)` → `Subscription`
`POST /v1/subscriptions/{subscription_id}/resume`


Resume a paused subscription.

#### `subscriptions.retrieve(subscription_id)` → `Subscription`
`GET /v1/subscriptions/{subscription_id}`


Retrieve a subscription by id.

Raises:
    NotFoundError: 404 ``SUBSCRIPTION_NOT_FOUND``.

#### `subscriptions.retrieve_upcoming_invoice(subscription_id)` → `UpcomingInvoice`
`GET /v1/subscriptions/{subscription_id}/upcoming-invoice`


Preview the next invoice without charging or storing anything.

#### `subscriptions.update(subscription_id, default_payment_method_id?, metadata?)` → `Subscription`
`PATCH /v1/subscriptions/{subscription_id}`


Edit metadata or the default payment method.

For price/quantity/interval changes use :meth:`change` — those prorate.
At least one field is required.

#### `subscriptions.update_payment_method(subscription_id, payment_method_reference?, checkout_token?)` → `PaymentMethod`
`POST /v1/subscriptions/{subscription_id}/payment-method`


Swap the payment method that bills this subscription — the card-update path
during dunning.

Pass exactly one of ``payment_method_reference`` or ``checkout_token``.
Returns the newly-attached :class:`~nombaone.PaymentMethod`. (The OpenAPI spec
declares a ``Subscription`` here, but the deployed API returns the payment
method — the SDK follows the runtime.)

### `nombaone.subscriptions.schedule`

Scheduled (next-cycle) changes queued against a subscription (``…/schedule``).

#### `subscriptions.schedule.create(subscription_id, price_id, quantity?, effective_at?)` → `SubscriptionScheduleObject`
`POST /v1/subscriptions/{subscription_id}/schedule`


Queue a change for the next cycle boundary.

The safe way to switch billing intervals (mid-cycle interval proration is
unsupported).

Raises:
    ConflictError: 409 ``SUBSCRIPTION_SCHEDULE_CONFLICT``.

#### `subscriptions.schedule.release(subscription_id)` → `SubscriptionScheduleObject`
`DELETE /v1/subscriptions/{subscription_id}/schedule`


Cancel the pending schedule before it applies.

#### `subscriptions.schedule.retrieve(subscription_id)` → `SubscriptionScheduleObject`
`GET /v1/subscriptions/{subscription_id}/schedule`


Retrieve the subscription's schedule.

Raises:
    NotFoundError: 404 ``SUBSCRIPTION_SCHEDULE_NOT_FOUND``.

### `nombaone.subscriptions.dunning`

Read-only view into a subscription's recovery state (``…/dunning``).

#### `subscriptions.dunning.list_attempts(subscription_id, limit?, cursor?)` → `SyncPage[DunningAttempt]`
`GET /v1/subscriptions/{subscription_id}/dunning/attempts`


List every recovery attempt, newest first.

#### `subscriptions.dunning.retrieve(subscription_id)` → `DunningState`
`GET /v1/subscriptions/{subscription_id}/dunning`


Where the subscription stands in dunning.

Check ``grace_access_until`` before cutting access — ``past_due`` usually
means "not yet", not "no".

### `nombaone.invoices`

Invoices — read what the billing engine produced; void what should never be collected.

#### `invoices.list(customer_id?, subscription_id?, status?, limit?, cursor?)` → `SyncPage[Invoice]`
`GET /v1/invoices`


List invoices, newest first.

Args:
    status: The list filter accepts ``draft`` | ``open`` | ``paid`` |
        ``void`` | ``uncollectible`` only (no ``partially_paid``, though
        invoice objects can carry that status).

Example::

    for invoice in nombaone.invoices.list(status="open"):
        print(invoice.id, invoice.amount_due_in_kobo)

#### `invoices.retrieve(invoice_id)` → `Invoice`
`GET /v1/invoices/{invoice_id}`


Retrieve an invoice by id.

Raises:
    NotFoundError: 404 ``INVOICE_NOT_FOUND``.

#### `invoices.void(invoice_id, comment?)` → `Invoice`
`POST /v1/invoices/{invoice_id}/void`


Void an open, unpaid invoice.

Paid invoices can't be voided — refund the settlement instead.

Raises:
    ConflictError: 409 ``INVOICE_NOT_VOIDABLE``.
    ConflictError: 409 ``INVOICE_ALREADY_PAID``.

### `nombaone.coupons`

Coupons — discount rules you apply via ``customers.apply_discount`` / ``subscriptions.apply_discount``.

#### `coupons.create(code, duration, amount_off_in_kobo?, percent_off?, duration_in_cycles?, redeem_by?, max_redemptions?, metadata?)` → `Coupon`
`POST /v1/coupons`


Create a coupon.

Args:
    duration: ``once`` | ``repeating`` | ``forever``.
    amount_off_in_kobo: Fixed discount, **integer kobo** (``₦1.00 == 100``).
    percent_off: Percentage discount, 1–100.
    duration_in_cycles: Required when ``duration`` is ``repeating``.

Set **exactly one** of ``amount_off_in_kobo`` / ``percent_off``.

Raises:
    ValidationError: 422 ``COUPON_INVALID_DEFINITION`` — set exactly one of
        ``amount_off_in_kobo`` / ``percent_off``.

#### `coupons.list(limit?, cursor?)` → `SyncPage[Coupon]`
`GET /v1/coupons`


List coupons, newest first.

#### `coupons.retrieve(coupon_id)` → `Coupon`
`GET /v1/coupons/{coupon_id}`


Retrieve a coupon by id.

Raises:
    NotFoundError: 404 ``COUPON_NOT_FOUND``.

#### `coupons.update(coupon_id, redeem_by?, max_redemptions?, metadata?)` → `Coupon`
`PATCH /v1/coupons/{coupon_id}`


Update a coupon's redeem-by, max redemptions, or metadata.

### `nombaone.payment_methods`

Payment methods — cards (via hosted checkout), direct-debit mandates (see ``nombaone.mandates``), and virtual accounts for the transfer rail.

#### `payment_methods.create_virtual_account(customer_ref, expected_amount?, expiry_date?)` → `VirtualAccount`
`POST /v1/payment-methods/virtual-account`


Issue a dedicated virtual account (NUBAN) so the customer can pay by transfer.

The engine matches inbound transfers to invoices by reference and exact
integer-kobo amount — collection is never instantly final; it completes
when the transfer arrives and reconciles.

#### `payment_methods.list(customer_ref?, limit?, cursor?)` → `SyncPage[PaymentMethod]`
`GET /v1/payment-methods`


List payment methods, newest first. (Filter name is ``customerRef``.)

#### `payment_methods.remove(payment_method_id)` → `PaymentMethod`
`DELETE /v1/payment-methods/{payment_method_id}`


Detach a payment method.

Subscriptions still billing against it will need a replacement
(``SUBSCRIPTION_PAYMENT_METHOD_REQUIRED`` at the next charge otherwise).

#### `payment_methods.retrieve(payment_method_id)` → `PaymentMethod`
`GET /v1/payment-methods/{payment_method_id}`


Retrieve a payment method by id.

Raises:
    NotFoundError: 404 ``PAYMENT_METHOD_NOT_FOUND``.

#### `payment_methods.set_default(payment_method_id)` → `PaymentMethod`
`POST /v1/payment-methods/{payment_method_id}/default`


Make this the customer's default payment method.

#### `payment_methods.setup(customer_ref, amount_in_kobo, callback_url)` → `CheckoutSetup`
`POST /v1/payment-methods/setup`


Start a hosted-checkout card capture.

Card entry happens on the PCI hosted page — no card data ever touches your
servers. The method appears as ``setup_pending`` until the customer
completes checkout; redirect them to the returned ``checkout_link``.

Args:
    customer_ref: The customer this card will belong to (``nbo…cus``).
    amount_in_kobo: The validation charge, **integer kobo** (``₦1.00 == 100``).
    callback_url: Where the hosted checkout returns the customer afterwards.

Example::

    setup = nombaone.payment_methods.setup(
        customer_ref=customer.id, amount_in_kobo=5_000,
        callback_url="https://example.com/billing/return",
    )
    # redirect the customer to setup.checkout_link

### `nombaone.mandates`

Direct-debit mandates (NIBSS).

#### `mandates.create(customer_ref, customer_account_number, bank_code, customer_name, customer_account_name, customer_phone_number, customer_address, narration, max_amount_in_kobo, frequency?, start_date?, end_date?)` → `MandateSetup`
`POST /v1/mandates`


Create a mandate. The SDK sends an ``Idempotency-Key`` automatically.

Args:
    bank_code: CBN 3-digit bank code (058 GTB · 044 Access · 033 UBA · …).
    max_amount_in_kobo: Hard per-debit ceiling, **integer kobo**
        (``₦1.00 == 100``). Charges above it fail with
        ``MANDATE_MAX_AMOUNT_EXCEEDED``.
    frequency: ``variable`` | ``weekly`` | ``every_two_weeks`` | ``monthly``
        (default) | ``every_two_months`` | ``every_three_months`` |
        ``every_four_months`` | ``every_six_months`` | ``every_twelve_months``.

Relay ``mandate.consent_instruction`` to the customer, then wait for the
webhook — do not charge before the mandate is active.

Example::

    mandate = nombaone.mandates.create(
        customer_ref=customer.id, customer_account_number="0123456789",
        bank_code="058", customer_name="Ada Lovelace",
        customer_account_name="Ada Lovelace", customer_phone_number="+2348012345678",
        customer_address="1 Marina, Lagos", narration="Acme Pro subscription",
        max_amount_in_kobo=500_000,
    )

#### `mandates.retrieve(mandate_id)` → `PaymentMethod`
`GET /v1/mandates/{mandate_id}`


Check a mandate's current standing.

Returns the underlying **payment-method** row (its ``status`` moves
``consent_pending`` → ``active``), not a mandate object.

### `nombaone.settlements`

Settlements — where collected money lands, and how it leaves under the escrow lock.

#### `settlements.create_payout(amount_in_kobo, bank_code, account_number)` → `Payout`
`POST /v1/settlements/payout`


Withdraw settled funds to your bank account.

**Money moves here, and the ``Idempotency-Key`` doubles as the payout's
durable ``merchantTxRef``.** Always pass an explicit, stable
``options=RequestOptions(idempotency_key=…)`` (e.g. your own payout id) — an
auto-generated key protects SDK-level retries, but a brand-new process
retrying with a fresh key would create a **second payout**.

Args:
    amount_in_kobo: **Integer kobo** (``₦1.00 == 100``).
    bank_code: CBN 3-digit bank code.

Raises:
    ConflictError: 409 ``ESCROW_LOCKED``.
    ValidationError: 422 ``PAYOUT_EXCEEDS_AVAILABLE``.

Example::

    payout = nombaone.settlements.create_payout(
        amount_in_kobo=5_000_000, bank_code="058", account_number="0123456789",
        options=RequestOptions(idempotency_key=f"payout-{my_payout_row.id}"),
    )

#### `settlements.list(status?, limit?, cursor?)` → `SyncPage[Settlement]`
`GET /v1/settlements`


List settlements, newest first.

#### `settlements.refund(settlement_id, amount_in_kobo?)` → `Refund`
`POST /v1/settlements/{settlement_id}/refund`


Refund a settlement's tenant share. The platform fee is never refunded.

**Money moves here.** The SDK sends an ``Idempotency-Key`` automatically,
but pass your own stable ``options=RequestOptions(idempotency_key=…)`` so a
retry from a *new process* cannot refund twice.

Args:
    amount_in_kobo: **Integer kobo**. Defaults to the full remaining
        refundable amount.

Raises:
    ConflictError: 409 ``REFUND_ALREADY_REFUNDED``.
    ValidationError: 422 ``REFUND_AMOUNT_EXCEEDS_NET``.

#### `settlements.retrieve(settlement_id)` → `Settlement`
`GET /v1/settlements/{settlement_id}`


Retrieve a settlement by id.

Raises:
    NotFoundError: 404 ``SETTLEMENT_NOT_FOUND``.

#### `settlements.retrieve_escrow()` → `Escrow`
`GET /v1/settlements/escrow`


Your escrow lock and available-to-withdraw balance.

### `nombaone.webhook_endpoints`

Webhook endpoints — register and manage the URLs that receive signed events.

#### `webhook_endpoints.create(url, enabled_events?)` → `WebhookEndpointWithSecret`
`POST /v1/webhooks`


Register an endpoint.

The response includes the full ``signing_secret`` **exactly once** — store
it in your secret manager immediately.

Example::

    endpoint = nombaone.webhook_endpoints.create(
        url="https://example.com/nombaone/webhooks",
        enabled_events=["invoice.paid", "invoice.payment_failed"],
    )
    store_secret("NOMBAONE_WEBHOOK_SECRET", endpoint.signing_secret)

#### `webhook_endpoints.delete(endpoint_id)` → `WebhookEndpoint`
`DELETE /v1/webhooks/{endpoint_id}`


Delete an endpoint. Pending deliveries to it are retired.

#### `webhook_endpoints.list(limit?, cursor?)` → `SyncPage[WebhookEndpoint]`
`GET /v1/webhooks`


List your endpoints.

#### `webhook_endpoints.retrieve(endpoint_id)` → `WebhookEndpoint`
`GET /v1/webhooks/{endpoint_id}`


Retrieve an endpoint by id.

#### `webhook_endpoints.rotate_secret(endpoint_id)` → `RotatedWebhookSecret`
`POST /v1/webhooks/{endpoint_id}/rotate-secret`


Rotate the signing secret.

The new secret is returned **exactly once**; the old one is briefly honored
so you can roll without dropping in-flight deliveries.

#### `webhook_endpoints.update(endpoint_id, url?, enabled_events?, disabled?)` → `WebhookEndpoint`
`PATCH /v1/webhooks/{endpoint_id}`


Update url, event subscription, or enabled state (``disabled=True`` pauses).

### `nombaone.webhook_endpoints.deliveries`

Deliveries under an endpoint: inspect and replay.

#### `webhook_endpoints.deliveries.list(endpoint_id, status?, event_type?, endpoint?, limit?, cursor?)` → `SyncPage[WebhookDelivery]`
`GET /v1/webhooks/{endpoint_id}/deliveries`


List an endpoint's deliveries, newest first.

#### `webhook_endpoints.deliveries.replay(endpoint_id, delivery_id)` → `WebhookDelivery`
`POST /v1/webhooks/{endpoint_id}/deliveries/{delivery_id}/replay`


Redeliver a past delivery.

The **original event id is kept**, so a receiver that dedupes on
``event.id`` will correctly treat it as already-seen.

#### `webhook_endpoints.deliveries.retrieve(endpoint_id, delivery_id)` → `WebhookDelivery`
`GET /v1/webhooks/{endpoint_id}/deliveries/{delivery_id}`


Retrieve one delivery.

### `nombaone.events`

Events — the log behind every webhook.

#### `events.catalog()` → `dict[str, EventCatalogEntry]`
`GET /v1/events/catalog`


The machine-readable event catalog.

Every event type the platform can emit, keyed by type, with a description
and its ``data`` keys — useful for building subscription pickers or codegen.

#### `events.list(type?, limit?, cursor?)` → `SyncPage[DomainEvent]`
`GET /v1/events`


List events, newest first. Filter to one catalog ``type`` (e.g. ``invoice.paid``).

Example::

    for event in nombaone.events.list(type="invoice.paid"):
        print(event.id, event.payload)

#### `events.retrieve(event_id)` → `DomainEvent`
`GET /v1/events/{event_id}`


Retrieve one event by id (``nbo…evt``).

### `nombaone.organization`

Organization settings — configuration, not a billing object.

#### `organization.retrieve()` → `TenantSettings`
`GET /v1/organization`


Read org-level settings (limits, settlement mode, branding, statuses).

#### `organization.update(monthly_request_quota?, settlement_mode?, branding?)` → `TenantSettings`
`PUT /v1/organization`


Update tenant-editable settings. At least one field is required.

Args:
    settlement_mode: ``split_at_collection`` | ``collect_then_payout``.
    branding: A mapping with camelCase keys ``displayName``,
        ``supportEmail``, ``logoUrl``, ``primaryColorHex``.

### `nombaone.organization.billing`

Billing + dunning policy under ``/organization/billing``.

#### `organization.billing.retrieve()` → `BillingSettings`
`GET /v1/organization/billing`


Read the org's billing + dunning policy.

#### `organization.billing.update(partial_collection_enabled?, proration_credit_policy?, dunning_max_attempts?, dunning_intervals_hours?, dunning_max_window_hours?, grace_period_hours?, payday_days?, payday_pull_forward_days?, payday_bias_enabled?, default_collection_method?, comms_enabled?)` → `BillingSettings`
`PUT /v1/organization/billing`


Update the billing policy. PUT semantics, but only supplied keys change.

Example::

    nombaone.organization.billing.update(
        payday_bias_enabled=True, payday_days=[25, 28, 30],
    )

### `nombaone.metrics`

Metrics — MRR, churn, and the dunning funnel.

#### `metrics.billing(from_?, to?)` → `BillingMetrics`
`GET /v1/metrics/billing`


Billing KPIs over a window (defaults to a recent window server-side).

Args:
    from_: ISO-8601 date-time, start of the window (wire param ``from``).
    to: ISO-8601 date-time, end of the window.

Example::

    metrics = nombaone.metrics.billing()
    print(f"MRR ₦{metrics.mrr_in_kobo / 100}")

### `nombaone.sandbox`

**Sandbox only.** Simulation instruments that make billing outcomes happen on demand.

#### `sandbox.advance_cycle(subscription_id)` → `AdvanceCycleResult`
`POST /v1/sandbox/subscriptions/{subscription_id}/advance-cycle`


**Sandbox only.** The test clock: run the subscription's next billing cycle now.

Runs through the real engine — invoice, charge, ledger, webhooks and all.

Example::

    result = nombaone.sandbox.advance_cycle(subscription.id)
    print(result.outcome)               # "paid"
    print(result.invoice.total_in_kobo) # the real invoice it produced

#### `sandbox.create_payment_method(customer_id, behavior?, kind?)` → `PaymentMethod`
`POST /v1/sandbox/payment-methods`


**Sandbox only.** Mint a ready, chargeable test payment method.

Its ``behavior`` decides every future charge outcome deterministically.

Args:
    behavior: ``success`` (default) | ``decline_insufficient_funds`` |
        ``decline_expired_card`` | ``decline_do_not_honor`` | ``requires_otp``.
    kind: ``card`` (default) | ``mandate`` (simulates silent direct debit).

Example::

    method = nombaone.sandbox.create_payment_method(
        customer_id=customer.id, behavior="decline_insufficient_funds",
    )

#### `sandbox.simulate_webhook(type, payload?)` → `WebhookSimulation`
`POST /v1/sandbox/webhooks/simulate`


**Sandbox only.** Emit a real, signed catalog event to your registered endpoints.

The genuine pipeline (real secret, real signature, real retries), not a
mock. The sandbox sends no organic webhooks; this is how you rehearse your
handler.

Args:
    type: Any catalog event type, e.g. ``invoice.payment_failed``.
    payload: Shapes the delivery's ``data`` object.

Example::

    nombaone.sandbox.simulate_webhook(
        type="invoice.payment_failed",
        payload={"reference": invoice.id, "reason": "insufficient_funds"},
    )

### `nombaone.webhooks`

Verify + parse incoming webhook deliveries (pure crypto, no API calls).

#### `webhooks.construct_event(payload, signature_header, secret, tolerance?)` → `WebhookEvent`

Verify a delivery's signature and timestamp, then parse the typed event.

This is the one call your handler needs. Delivery is **at-least-once** —
after verification, dedupe on ``event.event.id`` before acting.

Args:
    payload: The exact raw request body (``str`` or ``bytes``).
    signature_header: The ``X-Nombaone-Signature`` header value.
    secret: The endpoint's signing secret (shown once at creation).
    tolerance: Max allowed timestamp age in seconds (default 300).

Raises:
    WebhookVerificationError: On a missing/malformed header, a stale
        timestamp, an invalid signature, or a non-JSON body.

Example (Flask)::

    @app.post("/nombaone/webhooks")
    def hook():
        event = webhooks.construct_event(
            request.get_data(),  # the RAW body — never re-serialize
            request.headers.get("x-nombaone-signature", ""),
            os.environ["NOMBAONE_WEBHOOK_SECRET"],
        )
        if already_processed(event.event.id):
            return "", 200
        if event.type == "invoice.paid":
            unlock(event.data["reference"])
        return "", 200  # respond 2xx fast; do heavy work async

#### `webhooks.generate_test_header(payload, secret, timestamp?)` → `str`

Build a valid ``X-Nombaone-Signature`` header for a payload.

For testing your own handler without waiting on a real delivery.

Example::

    payload = json.dumps({"id": "nbo…whd", "type": "invoice.paid", "event": {...}, "data": {}})
    header = webhooks.generate_test_header(payload, "nbo_whsec_test")
    event = webhooks.construct_event(payload, header, "nbo_whsec_test")

#### `webhooks.verify_signature(payload, signature_header, secret, tolerance?)` → `None`

Verify only (no parse).

Raises :class:`~nombaone.WebhookVerificationError` with a distinct message per
failure mode; returns ``None`` on success.

---

## 13. Response models (every field)

Wire name in parentheses. Fields without a default are always present; `Optional` / `= None` fields may be null. Enum-like `str` fields list their known values (the SDK keeps them open for forward-compatibility).

### `AdvanceCycleResult`
What forcing one billing cycle produced.

- `domain` (wire `domain`): `str` — required
- `subscription_id` (wire `subscriptionId`): `str` — required
- `outcome` (wire `outcome`): `str` — required
- `invoice` (wire `invoice`): `Invoice` — required

### `BillingMetrics`
Billing KPIs, computed from the ledger on read — never stored, never stale.

- `domain` (wire `domain`): `str` — required
- `mrr_in_kobo` (wire `mrrInKobo`): `int` — required
- `active_count` (wire `activeCount`): `int` — required
- `voluntary_churn` (wire `voluntaryChurn`): `int` — required
- `involuntary_churn` (wire `involuntaryChurn`): `int` — required
- `failed_charge_rate` (wire `failedChargeRate`): `float` — required
- `dunning_recovery_rate` (wire `dunningRecoveryRate`): `float` — required
- `dunning_funnel` (wire `dunningFunnel`): `DunningFunnel` — required
- `window_from` (wire `windowFrom`): `str` — required
- `window_to` (wire `windowTo`): `str` — required

### `BillingSettings`
Your org-wide billing + dunning policy.

- `domain` (wire `domain`): `str` — required
- `partial_collection_enabled` (wire `partialCollectionEnabled`): `bool` — required
- `proration_credit_policy` (wire `prorationCreditPolicy`): `str` — required
- `dunning_max_attempts` (wire `dunningMaxAttempts`): `int` — required
- `dunning_intervals_hours` (wire `dunningIntervalsHours`): `list[int]` — optional
- `dunning_max_window_hours` (wire `dunningMaxWindowHours`): `int` — required
- `grace_period_hours` (wire `gracePeriodHours`): `int` — required
- `payday_days` (wire `paydayDays`): `list[int]` — optional
- `payday_pull_forward_days` (wire `paydayPullForwardDays`): `int` — required
- `payday_bias_enabled` (wire `paydayBiasEnabled`): `bool` — required
- `default_collection_method` (wire `defaultCollectionMethod`): `str` — required
- `comms_enabled` (wire `commsEnabled`): `bool` — required

### `CheckoutSetup`
A hosted-checkout handoff: send the customer to ``checkout_link``.

- `domain` (wire `domain`): `str` — required
- `reference` (wire `reference`): `str` — required
- `checkout_link` (wire `checkoutLink`): `str` — required

### `Coupon`
A reusable discount rule.

- `domain` (wire `domain`): `str` — required
- `id` (wire `id`): `str` — required
- `code` (wire `code`): `str` — required
- `duration` (wire `duration`): `str` — required
- `amount_off_in_kobo` (wire `amountOffInKobo`): `Optional[int]` — optional
- `percent_off` (wire `percentOff`): `Optional[float]` — optional
- `duration_in_cycles` (wire `durationInCycles`): `Optional[int]` — optional
- `redeem_by` (wire `redeemBy`): `Optional[str]` — optional
- `max_redemptions` (wire `maxRedemptions`): `Optional[int]` — optional
- `times_redeemed` (wire `timesRedeemed`): `int` — required
- `mode` (wire `mode`): `str` — required
- `created_at` (wire `createdAt`): `str` — required

### `CreditBalance`
A customer's live credit position: total balance plus the grants behind it.

- `domain` (wire `domain`): `str` — required
- `customer_id` (wire `customerId`): `str` — required
- `balance_in_kobo` (wire `balanceInKobo`): `int` — required
- `grants` (wire `grants`): `list[CreditGrant]` — optional

### `CreditGrant`
A grant of credit that future invoices draw down before charging any rail.

- `domain` (wire `domain`): `str` — required
- `id` (wire `id`): `str` — required
- `customer_id` (wire `customerId`): `str` — required
- `amount_in_kobo` (wire `amountInKobo`): `int` — required
- `remaining_in_kobo` (wire `remainingInKobo`): `int` — required
- `source` (wire `source`): `str` — required
- `source_reference` (wire `sourceReference`): `Optional[str]` — optional
- `mode` (wire `mode`): `str` — required
- `voided_at` (wire `voidedAt`): `Optional[str]` — optional
- `created_at` (wire `createdAt`): `str` — required

### `Customer`
A subscriber — the person or business you bill.

- `domain` (wire `domain`): `str` — required
- `id` (wire `id`): `str` — required
- `email` (wire `email`): `str` — required
- `name` (wire `name`): `str` — required
- `phone` (wire `phone`): `Optional[str]` — optional
- `metadata` (wire `metadata`): `dict[str, Any]` — optional
- `mode` (wire `mode`): `str` — required
- `created_at` (wire `createdAt`): `str` — required
- `updated_at` (wire `updatedAt`): `str` — required

### `Discount`
A coupon applied to a customer or subscription (the *application*, not the coupon).

- `domain` (wire `domain`): `str` — required
- `id` (wire `id`): `str` — required
- `coupon_id` (wire `couponId`): `str` — required
- `customer_id` (wire `customerId`): `Optional[str]` — optional
- `subscription_id` (wire `subscriptionId`): `Optional[str]` — optional
- `status` (wire `status`): `str` — required
- `cycles_remaining` (wire `cyclesRemaining`): `Optional[int]` — optional
- `start_at` (wire `startAt`): `str` — required
- `end_at` (wire `endAt`): `Optional[str]` — optional
- `mode` (wire `mode`): `str` — required
- `created_at` (wire `createdAt`): `str` — required

### `DomainEvent`
An entry in the append-only domain-event log — the audit trail behind every webhook.

- `domain` (wire `domain`): `str` — required
- `id` (wire `id`): `str` — required
- `type` (wire `type`): `str` — required
- `payload` (wire `payload`): `dict[str, Any]` — optional
- `created_at` (wire `createdAt`): `str` — required

### `DunningAttempt`
One retry in a recovery run.

- `domain` (wire `domain`): `str` — required
- `id` (wire `id`): `str` — required
- `attempt_number` (wire `attemptNumber`): `int` — required
- `status` (wire `status`): `str` — required
- `branch` (wire `branch`): `str` — required
- `rail_key` (wire `railKey`): `Optional[str]` — optional
- `failure_reason` (wire `failureReason`): `Optional[str]` — optional
- `gateway_message` (wire `gatewayMessage`): `Optional[str]` — optional
- `outcome` (wire `outcome`): `Optional[str]` — optional
- `scheduled_at` (wire `scheduledAt`): `str` — required
- `executed_at` (wire `executedAt`): `Optional[str]` — optional
- `next_attempt_at` (wire `nextAttemptAt`): `Optional[str]` — optional
- `created_at` (wire `createdAt`): `str` — required

### `DunningFunnel`
Recovery funnel counts inside a metrics window.

- `scheduled` (wire `scheduled`): `int` — required
- `attempting` (wire `attempting`): `int` — required
- `card_update_required` (wire `cardUpdateRequired`): `int` — required
- `rescheduled` (wire `rescheduled`): `int` — required
- `succeeded` (wire `succeeded`): `int` — required
- `exhausted` (wire `exhausted`): `int` — required

### `DunningState`
Where a subscription stands in recovery.

- `domain` (wire `domain`): `str` — required
- `subscription_ref` (wire `subscriptionRef`): `str` — required
- `invoice_ref` (wire `invoiceRef`): `Optional[str]` — optional
- `status` (wire `status`): `str` — required
- `attempts_used` (wire `attemptsUsed`): `int` — required
- `max_attempts` (wire `maxAttempts`): `int` — required
- `next_attempt_at` (wire `nextAttemptAt`): `Optional[str]` — optional
- `grace_access_until` (wire `graceAccessUntil`): `Optional[str]` — optional
- `attempts` (wire `attempts`): `list[DunningAttempt]` — optional

### `Escrow`
Your escrow lock and what is actually withdrawable right now.

- `domain` (wire `domain`): `str` — required
- `locked_in_kobo` (wire `lockedInKobo`): `int` — required
- `since` (wire `since`): `str` — required
- `balance_in_kobo` (wire `balanceInKobo`): `int` — required
- `min_withdrawable_in_kobo` (wire `minWithdrawableInKobo`): `int` — required
- `available_in_kobo` (wire `availableInKobo`): `int` — required

### `EventCatalogEntry`
One catalog entry: when the event fires and which ``data`` keys it carries.

- `when` (wire `when`): `str` — required
- `payload` (wire `payload`): `list[str]` — optional

### `Invoice`
What a billing cycle produced.

- `domain` (wire `domain`): `str` — required
- `id` (wire `id`): `str` — required
- `customer_id` (wire `customerId`): `str` — required
- `subscription_id` (wire `subscriptionId`): `Optional[str]` — optional
- `status` (wire `status`): `str` — required
- `billing_reason` (wire `billingReason`): `str` — required
- `subtotal_in_kobo` (wire `subtotalInKobo`): `int` — required
- `discount_total_in_kobo` (wire `discountTotalInKobo`): `int` — required
- `credit_total_in_kobo` (wire `creditTotalInKobo`): `int` — required
- `total_in_kobo` (wire `totalInKobo`): `int` — required
- `amount_due_in_kobo` (wire `amountDueInKobo`): `int` — required
- `amount_paid_in_kobo` (wire `amountPaidInKobo`): `int` — required
- `amount_remaining_in_kobo` (wire `amountRemainingInKobo`): `int` — required
- `currency` (wire `currency`): `str` — required
- `period_start` (wire `periodStart`): `Optional[str]` — optional
- `period_end` (wire `periodEnd`): `Optional[str]` — optional
- `due_date` (wire `dueDate`): `Optional[str]` — optional
- `line_items` (wire `lineItems`): `list[InvoiceLineItem]` — optional
- `finalized_at` (wire `finalizedAt`): `Optional[str]` — optional
- `paid_at` (wire `paidAt`): `Optional[str]` — optional
- `voided_at` (wire `voidedAt`): `Optional[str]` — optional
- `mode` (wire `mode`): `str` — required
- `created_at` (wire `createdAt`): `str` — required

### `InvoiceLineItem`
One line on an invoice. Amounts are integer kobo; discounts/credits are negative.

- `id` (wire `id`): `str` — required
- `kind` (wire `kind`): `str` — required
- `description` (wire `description`): `str` — required
- `amount_in_kobo` (wire `amountInKobo`): `int` — required
- `quantity` (wire `quantity`): `int` — required

### `MandateSetup`
What mandate creation hands back — consent is still pending at this point.

- `domain` (wire `domain`): `str` — required
- `reference` (wire `reference`): `str` — required
- `mandate_ref` (wire `mandateRef`): `str` — required
- `status` (wire `status`): `str` — required
- `consent_instruction` (wire `consentInstruction`): `str` — required

### `Pagination`
The cursor block returned at the top level of every list response.

- `limit` (wire `limit`): `int` — required
- `has_more` (wire `hasMore`): `bool` — required
- `next_cursor` (wire `nextCursor`): `Optional[str]` — optional

### `PaymentMethod`
How a customer pays.

- `domain` (wire `domain`): `str` — required
- `id` (wire `id`): `str` — required
- `customer_id` (wire `customerId`): `str` — required
- `kind` (wire `kind`): `str` — required
- `status` (wire `status`): `str` — required
- `is_default` (wire `isDefault`): `bool` — required
- `brand` (wire `brand`): `Optional[str]` — optional
- `last4` (wire `last4`): `Optional[str]` — optional
- `exp_month` (wire `expMonth`): `Optional[int]` — optional
- `exp_year` (wire `expYear`): `Optional[int]` — optional
- `mode` (wire `mode`): `str` — required
- `created_at` (wire `createdAt`): `str` — required
- `updated_at` (wire `updatedAt`): `str` — required

### `Payout`
A withdrawal of settled funds to your bank account.

- `domain` (wire `domain`): `str` — required
- `id` (wire `id`): `str` — required
- `sub_account_ref` (wire `subAccountRef`): `str` — required
- `amount_in_kobo` (wire `amountInKobo`): `int` — required
- `bank_code` (wire `bankCode`): `str` — required
- `account_number` (wire `accountNumber`): `str` — required
- `resolved_account_name` (wire `resolvedAccountName`): `Optional[str]` — optional
- `status` (wire `status`): `str` — required
- `provider_reference` (wire `providerReference`): `Optional[str]` — optional
- `failure_reason` (wire `failureReason`): `Optional[str]` — optional
- `created_at` (wire `createdAt`): `str` — required

### `Plan`
What you sell — "Pro", "Starter".

- `domain` (wire `domain`): `str` — required
- `id` (wire `id`): `str` — required
- `name` (wire `name`): `str` — required
- `description` (wire `description`): `Optional[str]` — optional
- `status` (wire `status`): `str` — required
- `metadata` (wire `metadata`): `dict[str, Any]` — optional
- `mode` (wire `mode`): `str` — required
- `created_at` (wire `createdAt`): `str` — required
- `updated_at` (wire `updatedAt`): `str` — required

### `Price`
How much a plan costs per billing interval.

- `domain` (wire `domain`): `str` — required
- `id` (wire `id`): `str` — required
- `plan_id` (wire `planId`): `str` — required
- `unit_amount_in_kobo` (wire `unitAmountInKobo`): `int` — required
- `currency` (wire `currency`): `str` — required
- `interval` (wire `interval`): `str` — required
- `interval_count` (wire `intervalCount`): `int` — required
- `usage_type` (wire `usageType`): `str` — required
- `billing_scheme` (wire `billingScheme`): `str` — required
- `trial_period_days` (wire `trialPeriodDays`): `int` — required
- `active` (wire `active`): `bool` — required
- `metadata` (wire `metadata`): `dict[str, Any]` — optional
- `mode` (wire `mode`): `str` — required
- `created_at` (wire `createdAt`): `str` — required

### `Refund`
A refund of a settlement's tenant share (the platform fee stays).

- `domain` (wire `domain`): `str` — required
- `id` (wire `id`): `str` — required
- `settlement_reference` (wire `settlementReference`): `str` — required
- `sub_account_ref` (wire `subAccountRef`): `str` — required
- `amount_in_kobo` (wire `amountInKobo`): `int` — required
- `status` (wire `status`): `str` — required
- `provider_reference` (wire `providerReference`): `Optional[str]` — optional
- `created_at` (wire `createdAt`): `str` — required

### `RotatedWebhookSecret`
Returned by ``rotate_secret`` — again, the only time this secret is visible.

- `domain` (wire `domain`): `str` — required
- `id` (wire `id`): `str` — required
- `signing_secret` (wire `signingSecret`): `str` — required
- `signing_secret_prefix` (wire `signingSecretPrefix`): `str` — required

### `SchedulePhase`
One phase of a subscription schedule.

- `start_index` (wire `startIndex`): `int` — required
- `price_id` (wire `priceId`): `str` — required
- `quantity` (wire `quantity`): `Optional[int]` — optional
- `consumed_at` (wire `consumedAt`): `Optional[str]` — optional

### `Settlement`
The integer-kobo split of one collection into fee + tenant share.

- `domain` (wire `domain`): `str` — required
- `id` (wire `id`): `str` — required
- `invoice_reference` (wire `invoiceReference`): `Optional[str]` — optional
- `sub_account_ref` (wire `subAccountRef`): `str` — required
- `split_reference` (wire `splitReference`): `Optional[str]` — optional
- `merchant_tx_ref` (wire `merchantTxRef`): `str` — required
- `gross_in_kobo` (wire `grossInKobo`): `int` — required
- `platform_fee_in_kobo` (wire `platformFeeInKobo`): `int` — required
- `net_to_tenant_in_kobo` (wire `netToTenantInKobo`): `int` — required
- `status` (wire `status`): `str` — required
- `created_at` (wire `createdAt`): `str` — required

### `Subscription`
One customer's recurring relationship with one price.

- `domain` (wire `domain`): `str` — required
- `id` (wire `id`): `str` — required
- `customer_id` (wire `customerId`): `str` — required
- `price_id` (wire `priceId`): `str` — required
- `status` (wire `status`): `str` — required
- `collection_method` (wire `collectionMethod`): `str` — required
- `current_period_index` (wire `currentPeriodIndex`): `int` — required
- `current_period_start` (wire `currentPeriodStart`): `Optional[str]` — optional
- `current_period_end` (wire `currentPeriodEnd`): `Optional[str]` — optional
- `trial_start` (wire `trialStart`): `Optional[str]` — optional
- `trial_end` (wire `trialEnd`): `Optional[str]` — optional
- `cancel_at_period_end` (wire `cancelAtPeriodEnd`): `bool` — required
- `canceled_at` (wire `canceledAt`): `Optional[str]` — optional
- `ended_at` (wire `endedAt`): `Optional[str]` — optional
- `cancellation_reason` (wire `cancellationReason`): `Optional[str]` — optional
- `default_payment_method_id` (wire `defaultPaymentMethodId`): `Optional[str]` — optional
- `items` (wire `items`): `list[SubscriptionItem]` — optional
- `latest_invoice_id` (wire `latestInvoiceId`): `Optional[str]` — optional
- `currency` (wire `currency`): `str` — required
- `mode` (wire `mode`): `str` — required
- `created_at` (wire `createdAt`): `str` — required

### `SubscriptionItem`
One priced line in a subscription.

- `id` (wire `id`): `str` — required
- `price_id` (wire `priceId`): `str` — required
- `quantity` (wire `quantity`): `int` — required

### `SubscriptionScheduleObject`
A queued change that applies at a period boundary instead of mid-cycle.

- `domain` (wire `domain`): `str` — required
- `id` (wire `id`): `str` — required
- `subscription_id` (wire `subscriptionId`): `str` — required
- `status` (wire `status`): `str` — required
- `phases` (wire `phases`): `list[SchedulePhase]` — optional
- `mode` (wire `mode`): `str` — required
- `created_at` (wire `createdAt`): `str` — required
- `updated_at` (wire `updatedAt`): `str` — required

### `TenantSettings`
Org-level configuration: limits, settlement mode, branding, webhook + Nomba account status.

- `domain` (wire `domain`): `str` — required
- `billing` (wire `billing`): `_TenantBilling` — required
- `webhook` (wire `webhook`): `_Webhook` — required
- `nomba_account` (wire `nombaAccount`): `_NombaAccount` — required

### `UpcomingInvoice`
A preview of the next cycle's invoice — nothing is charged or stored.

- `domain` (wire `domain`): `str` — required
- `subscription_id` (wire `subscriptionId`): `str` — required
- `period_index` (wire `periodIndex`): `int` — required
- `period_start` (wire `periodStart`): `str` — required
- `period_end` (wire `periodEnd`): `str` — required
- `billing_reason` (wire `billingReason`): `str` — required
- `subtotal_in_kobo` (wire `subtotalInKobo`): `int` — required
- `total_in_kobo` (wire `totalInKobo`): `int` — required
- `amount_due_in_kobo` (wire `amountDueInKobo`): `int` — required
- `currency` (wire `currency`): `str` — required
- `line_items` (wire `lineItems`): `list[InvoiceLineItem]` — optional
- `mode` (wire `mode`): `str` — required

### `VirtualAccount`
A dedicated NUBAN the customer pushes transfers to.

- `domain` (wire `domain`): `str` — required
- `reference` (wire `reference`): `str` — required
- `bank_name` (wire `bankName`): `str` — required
- `account_number` (wire `accountNumber`): `str` — required
- `account_name` (wire `accountName`): `str` — required
- `account_ref` (wire `accountRef`): `str` — required

### `WebhookDelivery`
One attempt-tracked delivery of an event to one endpoint.

- `domain` (wire `domain`): `str` — required
- `id` (wire `id`): `str` — required
- `event_type` (wire `eventType`): `str` — required
- `endpoint_id` (wire `endpointId`): `str` — required
- `event_id` (wire `eventId`): `str` — required
- `status` (wire `status`): `str` — required
- `attempts` (wire `attempts`): `int` — required
- `next_attempt_at` (wire `nextAttemptAt`): `Optional[str]` — optional
- `last_attempt_at` (wire `lastAttemptAt`): `Optional[str]` — optional
- `response_status` (wire `responseStatus`): `Optional[int]` — optional
- `replayed_at` (wire `replayedAt`): `Optional[str]` — optional
- `replay_count` (wire `replayCount`): `int` — required
- `created_at` (wire `createdAt`): `str` — required

### `WebhookEndpoint`
A URL you registered to receive signed event deliveries.

- `domain` (wire `domain`): `str` — required
- `id` (wire `id`): `str` — required
- `url` (wire `url`): `str` — required
- `enabled_events` (wire `enabledEvents`): `list[str]` — optional
- `signing_secret_prefix` (wire `signingSecretPrefix`): `str` — required
- `disabled_at` (wire `disabledAt`): `Optional[str]` — optional
- `created_at` (wire `createdAt`): `str` — required

### `WebhookEndpointWithSecret`
Returned by ``create`` only — the one time the full secret is visible.

- `domain` (wire `domain`): `str` — required
- `id` (wire `id`): `str` — required
- `url` (wire `url`): `str` — required
- `enabled_events` (wire `enabledEvents`): `list[str]` — optional
- `signing_secret_prefix` (wire `signingSecretPrefix`): `str` — required
- `disabled_at` (wire `disabledAt`): `Optional[str]` — optional
- `created_at` (wire `createdAt`): `str` — required
- `signing_secret` (wire `signingSecret`): `str` — required

### `WebhookEvent`
A verified, parsed webhook delivery.

- `id` (wire `id`): `str` — required
- `type` (wire `type`): `str` — required
- `event` (wire `event`): `WebhookEventInfo` — required
- `data` (wire `data`): `dict[str, Any]` — optional

### `WebhookEventInfo`
The underlying domain event carried by a delivery.

- `id` (wire `id`): `str` — required
- `type` (wire `type`): `str` — required
- `created_at` (wire `createdAt`): `str` — required

### `WebhookSimulation`
The minted event and how many endpoint deliveries fired.

- `domain` (wire `domain`): `str` — required
- `event` (wire `event`): `str` — required
- `type` (wire `type`): `str` — required
- `delivered_count` (wire `deliveredCount`): `int` — required

### `_Branding`
Base class for every response object.

- `display_name` (wire `displayName`): `Optional[str]` — optional
- `support_email` (wire `supportEmail`): `Optional[str]` — optional
- `logo_url` (wire `logoUrl`): `Optional[str]` — optional
- `primary_color_hex` (wire `primaryColorHex`): `Optional[str]` — optional

### `_Grace`
Base class for every response object.

- `grace_period_hours` (wire `gracePeriodHours`): `int` — required
- `dunning_max_attempts` (wire `dunningMaxAttempts`): `int` — required

### `_NombaAccount`
Base class for every response object.

- `account_ref` (wire `accountRef`): `Optional[str]` — optional
- `status` (wire `status`): `Optional[str]` — optional

### `_PlatformFee`
Base class for every response object.

- `bps` (wire `bps`): `Optional[int]` — optional
- `min_in_kobo` (wire `minInKobo`): `Optional[int]` — optional
- `max_in_kobo` (wire `maxInKobo`): `Optional[int]` — optional

### `_TenantBilling`
Base class for every response object.

- `rate_limit_per_minute` (wire `rateLimitPerMinute`): `Optional[int]` — optional
- `monthly_request_quota` (wire `monthlyRequestQuota`): `Optional[int]` — optional
- `settlement_mode` (wire `settlementMode`): `str` — required
- `platform_fee` (wire `platformFee`): `_PlatformFee` — required
- `grace` (wire `grace`): `_Grace` — required
- `branding` (wire `branding`): `_Branding` — required

### `_Webhook`
Base class for every response object.

- `url` (wire `url`): `Optional[str]` — optional
- `signing_secret_prefix` (wire `signingSecretPrefix`): `Optional[str]` — optional
- `configured` (wire `configured`): `bool` — required

---

## 14. Exceptions

- `NombaoneError` — Base class for everything this SDK raises.
  - `APIConnectionError` — The request never completed — DNS, connection reset, or transport failure.
    - `APITimeoutError` — A single attempt exceeded its timeout budget. Retried automatically.
  - `APIError` — A non-2xx response from the API.
    - `AuthenticationError` — 401 — missing, invalid, revoked, or wrong-environment API key.
    - `BadRequestError` — 400 — the request could not be understood.
    - `ConflictError` — 409 — conflicts with current state (including idempotency in-progress/reuse).
    - `NotFoundError` — 404 — no resource at that id in this environment.
    - `PermissionDeniedError` — 403 — valid key, but not allowed (missing scope, foreign resource).
    - `RateLimitError` — 429 — slow down; retry after :attr:`retry_after` seconds.
    - `ServerError` — 5xx — something failed on NombaOne's side; safe to retry (the SDK already did).
    - `ValidationError` — 422 — one or more fields invalid; see :attr:`APIError.fields`.
  - `WebhookVerificationError` — Webhook signature/timestamp verification failed. Reject the delivery.

---

## 15. `PUBLIC_ERROR_CODES` (the machine `code` values)

Exposed as `nombaone.PUBLIC_ERROR_CODES`. The `code` field is typed open (a future code never breaks parsing).

`CLIENT_INVALID_REQUEST`, `CLIENT_VALIDATION_FAILED`, `CLIENT_FORBIDDEN`, `CLIENT_ROUTE_NOT_FOUND`, `CLIENT_RESOURCE_NOT_FOUND`, `CLIENT_CONFLICT`, `INVALID_CURSOR`, `API_KEY_MISSING`, `API_KEY_INVALID`, `API_KEY_SCOPE_FORBIDDEN`, `API_KEY_ENVIRONMENT_MISMATCH`, `IDEMPOTENCY_KEY_MISSING`, `IDEMPOTENCY_KEY_REUSED`, `IDEMPOTENCY_IN_PROGRESS`, `RATE_LIMIT_EXCEEDED`, `QUOTA_EXCEEDED`, `PLATFORM_MAINTENANCE`, `WEBHOOK_SIGNATURE_INVALID`, `CUSTOMER_NOT_FOUND`, `CUSTOMER_EMAIL_TAKEN`, `PLAN_NOT_FOUND`, `PLAN_NAME_TAKEN`, `PLAN_ALREADY_ARCHIVED`, `PLAN_HAS_ACTIVE_SUBSCRIBERS`, `PRICE_NOT_FOUND`, `PRICE_PLAN_MISMATCH`, `PRICE_ALREADY_INACTIVE`, `PRICE_TIERED_NOT_SUPPORTED`, `PAYMENT_METHOD_NOT_FOUND`, `PAYMENT_METHOD_NOT_ACTIVE`, `PAYMENT_METHOD_KIND_MISMATCH`, `MANDATE_NOT_ACTIVE`, `MANDATE_MAX_AMOUNT_EXCEEDED`, `MANDATE_CONSENT_PENDING`, `SUBSCRIPTION_NOT_FOUND`, `SUBSCRIPTION_ILLEGAL_TRANSITION`, `SUBSCRIPTION_VERSION_CONFLICT`, `SUBSCRIPTION_NOT_TERMINAL`, `SUBSCRIPTION_PAYMENT_METHOD_REQUIRED`, `INVOICE_NOT_FOUND`, `INVOICE_ALREADY_FINALIZED`, `INVOICE_ALREADY_PAID`, `INVOICE_NOT_VOIDABLE`, `SUBSCRIPTION_SCHEDULE_NOT_FOUND`, `SUBSCRIPTION_SCHEDULE_CONFLICT`, `SUBSCRIPTION_SCHEDULE_INVALID_EFFECTIVE_AT`, `PRORATION_NOT_APPLICABLE`, `PRORATION_INTERVAL_SWITCH_UNSUPPORTED`, `COUPON_NOT_FOUND`, `COUPON_EXPIRED`, `COUPON_MAX_REDEMPTIONS_REACHED`, `COUPON_INVALID_DEFINITION`, `COUPON_ALREADY_APPLIED`, `DISCOUNT_NOT_FOUND`, `CREDIT_GRANT_NOT_FOUND`, `CREDIT_GRANT_ALREADY_VOIDED`, `CREDIT_INSUFFICIENT_BALANCE`, `CREDIT_INVALID_AMOUNT`, `DUNNING_NO_OPEN_INVOICE`, `DUNNING_ATTEMPT_NOT_FOUND`, `DUNNING_CARD_UPDATE_REQUIRED`, `DUNNING_ALREADY_TERMINAL`, `SETTLEMENT_NOT_FOUND`, `SETTLEMENT_SUBACCOUNT_NOT_FOUND`, `REFUND_ALREADY_REFUNDED`, `REFUND_AMOUNT_EXCEEDS_NET`, `ESCROW_LOCKED`, `PAYOUT_EXCEEDS_AVAILABLE`, `EXAMPLE_NOT_FOUND`, `SYSTEM_INTERNAL_ERROR`, `SYSTEM_UPSTREAM_ERROR`


---

## 16. Webhook event types

Branch on `event.type`. Delivery body shape: `{id, type, event: {id, type, createdAt}, data}`; dedupe on `event.event.id`.

- `customer.created`
- `customer.updated`
- `coupon.created`
- `discount.created`
- `discount.removed`
- `plan.created`
- `plan.updated`
- `plan.archived`
- `price.created`
- `price.deactivated`
- `subscription.created`
- `subscription.updated`
- `subscription.trial_will_end`
- `subscription.activated`
- `subscription.paused`
- `subscription.resumed`
- `subscription.canceled`
- `subscription.churned`
- `invoice.created`
- `invoice.finalized`
- `invoice.paid`
- `invoice.payment_failed`
- `invoice.payment_partially_collected`
- `invoice.payment_recovered`
- `invoice.action_required`
- `invoice.voided`
- `payment_method.attached`
- `payment_method.updated`
- `payment_method.expiring`
- `settlement.created`
- `settlement.refunded`
- `settlement.payout_created`


---

## 17. Key enumerations (open `str` values)

- **subscription status:** incomplete, incomplete_expired, trialing, active, past_due, paused, canceled
- **invoice status (object):** draft, open, partially_paid, paid, void, uncollectible
- **invoice status (list filter):** draft, open, paid, void, uncollectible
- **billing reason:** subscription_create, subscription_cycle, subscription_update, manual
- **payment method kind:** card, mandate, virtual_account
- **payment method status:** setup_pending, consent_pending, active, removed, expired
- **settlement status:** pending, settled, reconciled, failed, refunded
- **payout status:** pending, ledger_posted, succeeded, failed
- **refund status:** pending, ledger_only, succeeded, failed
- **coupon duration:** once, repeating, forever
- **price interval:** day, week, month, year
- **line-item kind:** subscription, proration, discount, credit, adjustment
- **cancel mode:** now, at_period_end
- **proration behavior:** create_prorations, none
- **collection method:** charge_automatically, send_invoice
- **mandate frequency:** variable, weekly, every_two_weeks, monthly, every_two_months, every_three_months, every_four_months, every_six_months, every_twelve_months
- **credit grant source:** downgrade_proration, manual, goodwill, coupon
- **dunning attempt status:** scheduled, attempting, succeeded, rescheduled, card_update_required, exhausted
- **sandbox behavior:** success, decline_insufficient_funds, decline_expired_card, decline_do_not_honor, requires_otp


---

## 18. Runnable examples in the repo

`examples/` holds five executable scripts to lift into docs verbatim: `01_quickstart.py`, `02_pagination.py`, `03_subscription_lifecycle.py`, `04_webhook_receiver.py`, `05_sandbox_dunning.py`.
