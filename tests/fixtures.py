"""Valid response-body fixtures mirroring the wire DTOs (camelCase, mode=sandbox).

Shared by the resource wire tests so response parsing succeeds and the same
shapes back the integration-style assertions.
"""

from __future__ import annotations

from typing import Any

T = "2026-07-05T10:00:00.000Z"

CUSTOMER: dict[str, Any] = {
    "domain": "customer",
    "id": "nbo000000000001cus",
    "email": "ada@example.com",
    "name": "Ada Lovelace",
    "phone": None,
    "metadata": {},
    "mode": "sandbox",
    "createdAt": T,
    "updatedAt": T,
}

PLAN: dict[str, Any] = {
    "domain": "plan",
    "id": "nbo000000000001pln",
    "name": "Pro",
    "description": None,
    "status": "active",
    "metadata": {},
    "mode": "sandbox",
    "createdAt": T,
    "updatedAt": T,
}

PRICE: dict[str, Any] = {
    "domain": "price",
    "id": "nbo000000000001prc",
    "planId": "nbo000000000001pln",
    "unitAmountInKobo": 250_000,
    "currency": "NGN",
    "interval": "month",
    "intervalCount": 1,
    "usageType": "licensed",
    "billingScheme": "per_unit",
    "trialPeriodDays": 0,
    "active": True,
    "metadata": {},
    "mode": "sandbox",
    "createdAt": T,
}

SUBSCRIPTION: dict[str, Any] = {
    "domain": "subscription",
    "id": "nbo000000000001sub",
    "customerId": "nbo000000000001cus",
    "priceId": "nbo000000000001prc",
    "status": "active",
    "collectionMethod": "charge_automatically",
    "currentPeriodIndex": 0,
    "currentPeriodStart": None,
    "currentPeriodEnd": None,
    "trialStart": None,
    "trialEnd": None,
    "cancelAtPeriodEnd": False,
    "canceledAt": None,
    "endedAt": None,
    "cancellationReason": None,
    "defaultPaymentMethodId": None,
    "items": [{"id": "nbo000000000001itm", "priceId": "nbo000000000001prc", "quantity": 1}],
    "latestInvoiceId": None,
    "currency": "NGN",
    "mode": "sandbox",
    "createdAt": T,
}

UPCOMING_INVOICE: dict[str, Any] = {
    "domain": "upcoming_invoice",
    "subscriptionId": "nbo000000000001sub",
    "periodIndex": 1,
    "periodStart": T,
    "periodEnd": T,
    "billingReason": "subscription_cycle",
    "subtotalInKobo": 250_000,
    "totalInKobo": 250_000,
    "amountDueInKobo": 250_000,
    "currency": "NGN",
    "lineItems": [],
    "mode": "sandbox",
}

SCHEDULE: dict[str, Any] = {
    "domain": "subscription_schedule",
    "id": "nbo000000000001sch",
    "subscriptionId": "nbo000000000001sub",
    "status": "active",
    "phases": [{"startIndex": 1, "priceId": "nbo000000000002prc", "consumedAt": None}],
    "mode": "sandbox",
    "createdAt": T,
    "updatedAt": T,
}

DUNNING_ATTEMPT: dict[str, Any] = {
    "domain": "dunning_attempt",
    "id": "nbo000000000001dun",
    "attemptNumber": 1,
    "status": "scheduled",
    "branch": "reschedule",
    "railKey": None,
    "failureReason": None,
    "gatewayMessage": None,
    "outcome": None,
    "scheduledAt": T,
    "executedAt": None,
    "nextAttemptAt": None,
    "createdAt": T,
}

DUNNING_STATE: dict[str, Any] = {
    "domain": "dunning_state",
    "subscriptionRef": "nbo000000000001sub",
    "invoiceRef": None,
    "status": "none",
    "attemptsUsed": 0,
    "maxAttempts": 4,
    "nextAttemptAt": None,
    "graceAccessUntil": None,
    "attempts": [],
}

INVOICE: dict[str, Any] = {
    "domain": "invoice",
    "id": "nbo000000000001inv",
    "customerId": "nbo000000000001cus",
    "subscriptionId": "nbo000000000001sub",
    "status": "open",
    "billingReason": "subscription_cycle",
    "subtotalInKobo": 250_000,
    "discountTotalInKobo": 0,
    "creditTotalInKobo": 0,
    "totalInKobo": 250_000,
    "amountDueInKobo": 250_000,
    "amountPaidInKobo": 0,
    "amountRemainingInKobo": 250_000,
    "currency": "NGN",
    "periodStart": None,
    "periodEnd": None,
    "dueDate": None,
    "lineItems": [
        {
            "id": "nbo000000000001lin",
            "kind": "subscription",
            "description": "Pro monthly",
            "amountInKobo": 250_000,
            "quantity": 1,
        }
    ],
    "finalizedAt": None,
    "paidAt": None,
    "voidedAt": None,
    "mode": "sandbox",
    "createdAt": T,
}

COUPON: dict[str, Any] = {
    "domain": "coupon",
    "id": "nbo000000000001cpn",
    "code": "LAUNCH20",
    "duration": "repeating",
    "amountOffInKobo": None,
    "percentOff": 20,
    "durationInCycles": 3,
    "redeemBy": None,
    "maxRedemptions": None,
    "timesRedeemed": 0,
    "mode": "sandbox",
    "createdAt": T,
}

DISCOUNT: dict[str, Any] = {
    "domain": "discount",
    "id": "nbo000000000001dsc",
    "couponId": "nbo000000000001cpn",
    "customerId": "nbo000000000001cus",
    "subscriptionId": None,
    "status": "active",
    "cyclesRemaining": None,
    "startAt": T,
    "endAt": None,
    "mode": "sandbox",
    "createdAt": T,
}

DOMAIN_EVENT: dict[str, Any] = {
    "domain": "event",
    "id": "nbo000000000001evt",
    "type": "invoice.paid",
    "payload": {"reference": "nbo000000000001inv"},
    "createdAt": T,
}

PAYMENT_METHOD: dict[str, Any] = {
    "domain": "payment_method",
    "id": "nbo000000000001pmt",
    "customerId": "nbo000000000001cus",
    "kind": "card",
    "status": "active",
    "isDefault": True,
    "brand": "visa",
    "last4": "4242",
    "expMonth": 12,
    "expYear": 2030,
    "mode": "sandbox",
    "createdAt": T,
    "updatedAt": T,
}

CHECKOUT_SETUP: dict[str, Any] = {
    "domain": "checkout_setup",
    "reference": "nbo000000000001pmt",
    "checkoutLink": "https://checkout.nombaone.xyz/s/abc",
}

VIRTUAL_ACCOUNT: dict[str, Any] = {
    "domain": "virtual_account",
    "reference": "nbo000000000001pmt",
    "bankName": "Wema Bank",
    "accountNumber": "1234567890",
    "accountName": "Ada Lovelace / Acme",
    "accountRef": "va_ref_001",
}

MANDATE_SETUP: dict[str, Any] = {
    "domain": "mandate_setup",
    "reference": "nbo000000000001pmt",
    "mandateRef": "mndt_001",
    "status": "consent_pending",
    "consentInstruction": "Dial *901*9# to authorize the mandate.",
}

SETTLEMENT: dict[str, Any] = {
    "domain": "settlement",
    "id": "nbo000000000001stl",
    "invoiceReference": "nbo000000000001inv",
    "subAccountRef": "sub_acct_1",
    "splitReference": None,
    "merchantTxRef": "tx_001",
    "grossInKobo": 250_000,
    "platformFeeInKobo": 5_000,
    "netToTenantInKobo": 245_000,
    "status": "settled",
    "createdAt": T,
}

REFUND: dict[str, Any] = {
    "domain": "refund",
    "id": "nbo000000000001ref",
    "settlementReference": "nbo000000000001stl",
    "subAccountRef": "sub_acct_1",
    "amountInKobo": 245_000,
    "status": "succeeded",
    "providerReference": None,
    "createdAt": T,
}

PAYOUT: dict[str, Any] = {
    "domain": "payout",
    "id": "nbo000000000001pay",
    "subAccountRef": "sub_acct_1",
    "amountInKobo": 5_000_000,
    "bankCode": "058",
    "accountNumber": "0123456789",
    "resolvedAccountName": "Acme Ltd",
    "status": "pending",
    "providerReference": None,
    "failureReason": None,
    "createdAt": T,
}

ESCROW: dict[str, Any] = {
    "domain": "escrow",
    "lockedInKobo": 0,
    "since": T,
    "balanceInKobo": 1_000_000,
    "minWithdrawableInKobo": 10_000,
    "availableInKobo": 1_000_000,
}

WEBHOOK_ENDPOINT: dict[str, Any] = {
    "domain": "webhook",
    "id": "nbo000000000001whk",
    "url": "https://example.com/nombaone/webhooks",
    "enabledEvents": ["invoice.paid", "invoice.payment_failed"],
    "signingSecretPrefix": "nbo_whsec_ab",
    "disabledAt": None,
    "createdAt": T,
}

WEBHOOK_ENDPOINT_WITH_SECRET: dict[str, Any] = {
    **WEBHOOK_ENDPOINT,
    "signingSecret": "nbo_whsec_0123456789abcdef0123456789abcdef",
}

ROTATED_SECRET: dict[str, Any] = {
    "domain": "webhook_secret",
    "id": "nbo000000000001whk",
    "signingSecret": "nbo_whsec_ffffffffffffffffffffffffffffffff",
    "signingSecretPrefix": "nbo_whsec_ff",
}

WEBHOOK_DELIVERY: dict[str, Any] = {
    "domain": "webhook_delivery",
    "id": "nbo000000000001whd",
    "eventType": "invoice.paid",
    "endpointId": "nbo000000000001whk",
    "eventId": "nbo000000000001evt",
    "status": "succeeded",
    "attempts": 1,
    "nextAttemptAt": None,
    "lastAttemptAt": T,
    "responseStatus": 200,
    "replayedAt": None,
    "replayCount": 0,
    "createdAt": T,
}

EVENT_CATALOG: dict[str, Any] = {
    "invoice.paid": {"when": "An invoice is fully collected.", "payload": ["reference"]},
    "customer.created": {"when": "A customer is created.", "payload": ["reference"]},
}

TENANT_SETTINGS: dict[str, Any] = {
    "domain": "organization",
    "billing": {
        "rateLimitPerMinute": 60,
        "monthlyRequestQuota": None,
        "settlementMode": "split_at_collection",
        "platformFee": {"bps": 150, "minInKobo": None, "maxInKobo": None},
        "grace": {"gracePeriodHours": 72, "dunningMaxAttempts": 4},
        "branding": {"displayName": "Acme"},
    },
    "webhook": {"url": None, "signingSecretPrefix": None, "configured": False},
    "nombaAccount": {"accountRef": None, "status": None},
}

BILLING_SETTINGS: dict[str, Any] = {
    "domain": "billing_settings",
    "partialCollectionEnabled": True,
    "prorationCreditPolicy": "credit_next_cycle",
    "dunningMaxAttempts": 4,
    "dunningIntervalsHours": [24, 48, 72],
    "dunningMaxWindowHours": 168,
    "gracePeriodHours": 72,
    "paydayDays": [25, 28, 30],
    "paydayPullForwardDays": 2,
    "paydayBiasEnabled": True,
    "defaultCollectionMethod": "charge_automatically",
    "commsEnabled": True,
}

BILLING_METRICS: dict[str, Any] = {
    "domain": "billing_metrics",
    "mrrInKobo": 5_000_000,
    "activeCount": 20,
    "voluntaryChurn": 1,
    "involuntaryChurn": 0,
    "failedChargeRate": 0.05,
    "dunningRecoveryRate": 0.8,
    "dunningFunnel": {
        "scheduled": 1,
        "attempting": 0,
        "cardUpdateRequired": 0,
        "rescheduled": 0,
        "succeeded": 2,
        "exhausted": 0,
    },
    "windowFrom": T,
    "windowTo": T,
}

ADVANCE_CYCLE: dict[str, Any] = {
    "domain": "advance_cycle_result",
    "subscriptionId": "nbo000000000001sub",
    "outcome": "paid",
    "invoice": INVOICE,
}

WEBHOOK_SIMULATION: dict[str, Any] = {
    "domain": "webhook_simulation",
    "event": "nbo000000000001evt",
    "type": "invoice.paid",
    "deliveredCount": 1,
}
