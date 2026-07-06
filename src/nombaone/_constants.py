"""Wire-contract constants — the exact strings SDK correctness depends on.

Hosts are hardcoded on purpose: the served OpenAPI ``servers`` block points at
localhost and must never be trusted for host derivation.
"""

from __future__ import annotations

#: The API version prefix. Applied in exactly one place (the transport), never
#: in per-resource paths.
API_PREFIX = "/v1"

#: Default host per environment, keyed by the mode derived from the API key
#: prefix. An explicit ``base_url`` always overrides these.
BASE_URLS: dict[str, str] = {
    "sandbox": "https://sandbox.api.nombaone.xyz",
    "live": "https://api.nombaone.xyz",
}

#: Per-attempt request timeout, in **seconds** (httpx-native units).
DEFAULT_TIMEOUT = 30.0

#: Automatic retry budget: 2 retries = 3 attempts total.
DEFAULT_MAX_RETRIES = 2

#: The longest a full-jitter backoff will ever wait, in seconds.
MAX_BACKOFF_SECONDS = 8.0

#: Base multiplier for the exponential backoff, in seconds.
BASE_BACKOFF_SECONDS = 0.5

#: HTTP statuses retried unconditionally (plus 409 IDEMPOTENCY_IN_PROGRESS,
#: which is handled specially — it is our own earlier attempt still in flight).
RETRYABLE_STATUS_CODES = frozenset({408, 429, 500, 502, 503, 504})

#: The single error code that makes a 409 retryable.
RETRYABLE_CONFLICT_CODE = "IDEMPOTENCY_IN_PROGRESS"

#: Fallback error code when the response body is missing or unparseable, keyed
#: by HTTP status. Mirrors the platform's own defaults.
DEFAULT_ERROR_CODE_BY_STATUS: dict[int, str] = {
    400: "CLIENT_INVALID_REQUEST",
    401: "API_KEY_INVALID",
    403: "CLIENT_FORBIDDEN",
    404: "CLIENT_RESOURCE_NOT_FOUND",
    409: "CLIENT_CONFLICT",
    422: "CLIENT_VALIDATION_FAILED",
    429: "RATE_LIMIT_EXCEEDED",
    502: "SYSTEM_UPSTREAM_ERROR",
    503: "SYSTEM_UPSTREAM_ERROR",
    504: "SYSTEM_UPSTREAM_ERROR",
}

#: Fallback when no status-specific default applies.
FALLBACK_ERROR_CODE = "SYSTEM_INTERNAL_ERROR"

#: The public error-code catalog, vendored from the platform's
#: ``PUBLIC_ERROR_CODES``. This is a **closed list kept open**: it is exposed so
#: callers can reference stable codes, but an unknown future code must never
#: break error parsing — see :class:`nombaone.APIError.code`, typed as ``str``.
PUBLIC_ERROR_CODES = (
    # Generic request errors
    "CLIENT_INVALID_REQUEST",
    "CLIENT_VALIDATION_FAILED",
    "CLIENT_FORBIDDEN",
    "CLIENT_ROUTE_NOT_FOUND",
    "CLIENT_RESOURCE_NOT_FOUND",
    "CLIENT_CONFLICT",
    "INVALID_CURSOR",
    # API-key auth
    "API_KEY_MISSING",
    "API_KEY_INVALID",
    "API_KEY_SCOPE_FORBIDDEN",
    "API_KEY_ENVIRONMENT_MISMATCH",
    # Idempotency
    "IDEMPOTENCY_KEY_MISSING",
    "IDEMPOTENCY_KEY_REUSED",
    "IDEMPOTENCY_IN_PROGRESS",
    # Rate limiting / platform
    "RATE_LIMIT_EXCEEDED",
    "QUOTA_EXCEEDED",
    "PLATFORM_MAINTENANCE",
    # Webhooks
    "WEBHOOK_SIGNATURE_INVALID",
    # Customers
    "CUSTOMER_NOT_FOUND",
    "CUSTOMER_EMAIL_TAKEN",
    # Plans & prices
    "PLAN_NOT_FOUND",
    "PLAN_NAME_TAKEN",
    "PLAN_ALREADY_ARCHIVED",
    "PLAN_HAS_ACTIVE_SUBSCRIBERS",
    "PRICE_NOT_FOUND",
    "PRICE_PLAN_MISMATCH",
    "PRICE_ALREADY_INACTIVE",
    "PRICE_TIERED_NOT_SUPPORTED",
    # Payment methods & mandates
    "PAYMENT_METHOD_NOT_FOUND",
    "PAYMENT_METHOD_NOT_ACTIVE",
    "PAYMENT_METHOD_KIND_MISMATCH",
    "MANDATE_NOT_ACTIVE",
    "MANDATE_MAX_AMOUNT_EXCEEDED",
    "MANDATE_CONSENT_PENDING",
    # Subscriptions & invoices
    "SUBSCRIPTION_NOT_FOUND",
    "SUBSCRIPTION_ILLEGAL_TRANSITION",
    "SUBSCRIPTION_VERSION_CONFLICT",
    "SUBSCRIPTION_NOT_TERMINAL",
    "SUBSCRIPTION_PAYMENT_METHOD_REQUIRED",
    "INVOICE_NOT_FOUND",
    "INVOICE_ALREADY_FINALIZED",
    "INVOICE_ALREADY_PAID",
    "INVOICE_NOT_VOIDABLE",
    # Schedules & proration
    "SUBSCRIPTION_SCHEDULE_NOT_FOUND",
    "SUBSCRIPTION_SCHEDULE_CONFLICT",
    "SUBSCRIPTION_SCHEDULE_INVALID_EFFECTIVE_AT",
    "PRORATION_NOT_APPLICABLE",
    "PRORATION_INTERVAL_SWITCH_UNSUPPORTED",
    # Coupons, discounts & credits
    "COUPON_NOT_FOUND",
    "COUPON_EXPIRED",
    "COUPON_MAX_REDEMPTIONS_REACHED",
    "COUPON_INVALID_DEFINITION",
    "COUPON_ALREADY_APPLIED",
    "DISCOUNT_NOT_FOUND",
    "CREDIT_GRANT_NOT_FOUND",
    "CREDIT_GRANT_ALREADY_VOIDED",
    "CREDIT_INSUFFICIENT_BALANCE",
    "CREDIT_INVALID_AMOUNT",
    # Dunning
    "DUNNING_NO_OPEN_INVOICE",
    "DUNNING_ATTEMPT_NOT_FOUND",
    "DUNNING_CARD_UPDATE_REQUIRED",
    "DUNNING_ALREADY_TERMINAL",
    # Settlement, refunds & payouts
    "SETTLEMENT_NOT_FOUND",
    "SETTLEMENT_SUBACCOUNT_NOT_FOUND",
    "REFUND_ALREADY_REFUNDED",
    "REFUND_AMOUNT_EXCEEDS_NET",
    "ESCROW_LOCKED",
    "PAYOUT_EXCEEDS_AVAILABLE",
    # Example scaffold
    "EXAMPLE_NOT_FOUND",
    # System fallbacks
    "SYSTEM_INTERNAL_ERROR",
    "SYSTEM_UPSTREAM_ERROR",
)
