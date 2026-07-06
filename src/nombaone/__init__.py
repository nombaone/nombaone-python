"""The official Python SDK for the NombaOne subscription-billing API.

Recurring billing for Nigeria over card, direct debit, and bank transfer, with
dunning that recovers and a ledger that never loses a kobo.

    import os
    from nombaone import Nombaone

    nombaone = Nombaone(os.environ["NOMBAONE_API_KEY"])

    plan = nombaone.plans.create(name="Pro")
    price = nombaone.plans.prices.create(plan.id, unit_amount_in_kobo=250_000, interval="month")
    customer = nombaone.customers.create(email="ada@example.com", name="Ada Lovelace")

There is an async twin, :class:`AsyncNombaone`, with the identical surface.
"""

from __future__ import annotations

from ._client import AsyncNombaone, BaseClient, Nombaone
from ._constants import BASE_URLS, PUBLIC_ERROR_CODES
from ._exceptions import (
    APIConnectionError,
    APIError,
    APITimeoutError,
    AuthenticationError,
    BadRequestError,
    ConflictError,
    NombaoneError,
    NotFoundError,
    PermissionDeniedError,
    RateLimitError,
    ServerError,
    ValidationError,
    WebhookVerificationError,
)
from ._models import (
    NOT_GIVEN,
    Kobo,
    Metadata,
    Mode,
    NombaModel,
    NotGiven,
    RequestOptions,
    ResponseInfo,
)
from ._pagination import AsyncPage, Pagination, SyncPage
from ._version import __version__
from .resources._shared import Discount, DomainEvent, InvoiceLineItem
from .resources.coupons import AsyncCoupons, Coupon, Coupons
from .resources.customers import (
    AsyncCustomers,
    CreditBalance,
    CreditGrant,
    Customer,
    Customers,
)
from .resources.events import AsyncEvents, EventCatalogEntry, Events
from .resources.invoices import AsyncInvoices, Invoice, Invoices
from .resources.mandates import AsyncMandates, Mandates, MandateSetup
from .resources.metrics import AsyncMetrics, BillingMetrics, DunningFunnel, Metrics
from .resources.organization import (
    AsyncOrganization,
    AsyncOrganizationBilling,
    BillingSettings,
    Organization,
    OrganizationBilling,
    TenantSettings,
)
from .resources.payment_methods import (
    AsyncPaymentMethods,
    CheckoutSetup,
    PaymentMethod,
    PaymentMethods,
    VirtualAccount,
)
from .resources.plans import (
    AsyncPlanPrices,
    AsyncPlans,
    Plan,
    PlanPrices,
    Plans,
)
from .resources.prices import AsyncPrices, Price, Prices
from .resources.sandbox import (
    AdvanceCycleResult,
    AsyncSandbox,
    Sandbox,
    WebhookSimulation,
)
from .resources.settlements import (
    AsyncSettlements,
    Escrow,
    Payout,
    Refund,
    Settlement,
    Settlements,
)
from .resources.subscriptions import (
    AsyncSubscriptionDunning,
    AsyncSubscriptions,
    AsyncSubscriptionSchedules,
    DunningAttempt,
    DunningState,
    SchedulePhase,
    Subscription,
    SubscriptionDunning,
    SubscriptionItem,
    Subscriptions,
    SubscriptionScheduleObject,
    SubscriptionSchedules,
    UpcomingInvoice,
)
from .resources.webhook_endpoints import (
    AsyncWebhookEndpointDeliveries,
    AsyncWebhookEndpoints,
    RotatedWebhookSecret,
    WebhookDelivery,
    WebhookEndpoint,
    WebhookEndpointDeliveries,
    WebhookEndpoints,
    WebhookEndpointWithSecret,
)
from .webhook_events import WEBHOOK_EVENT_TYPES, WebhookEvent, WebhookEventInfo
from .webhooks import Webhooks, webhooks

__all__ = [
    "__version__",
    # Clients
    "Nombaone",
    "AsyncNombaone",
    "BaseClient",
    # Per-call options & sentinels
    "RequestOptions",
    "ResponseInfo",
    "NOT_GIVEN",
    "NotGiven",
    # Shared types
    "NombaModel",
    "Mode",
    "Kobo",
    "Metadata",
    # Pagination
    "SyncPage",
    "AsyncPage",
    "Pagination",
    # Resource models
    "Customer",
    "CreditGrant",
    "CreditBalance",
    "Discount",
    "DomainEvent",
    "InvoiceLineItem",
    "Customers",
    "AsyncCustomers",
    "Plan",
    "Plans",
    "AsyncPlans",
    "PlanPrices",
    "AsyncPlanPrices",
    "Price",
    "Prices",
    "AsyncPrices",
    "Subscription",
    "SubscriptionItem",
    "UpcomingInvoice",
    "SubscriptionScheduleObject",
    "SchedulePhase",
    "DunningState",
    "DunningAttempt",
    "Subscriptions",
    "AsyncSubscriptions",
    "SubscriptionSchedules",
    "AsyncSubscriptionSchedules",
    "SubscriptionDunning",
    "AsyncSubscriptionDunning",
    "Invoice",
    "Invoices",
    "AsyncInvoices",
    "Coupon",
    "Coupons",
    "AsyncCoupons",
    "PaymentMethod",
    "CheckoutSetup",
    "VirtualAccount",
    "PaymentMethods",
    "AsyncPaymentMethods",
    "MandateSetup",
    "Mandates",
    "AsyncMandates",
    "Settlement",
    "Refund",
    "Payout",
    "Escrow",
    "Settlements",
    "AsyncSettlements",
    "WebhookEndpoint",
    "WebhookEndpointWithSecret",
    "RotatedWebhookSecret",
    "WebhookDelivery",
    "WebhookEndpoints",
    "AsyncWebhookEndpoints",
    "WebhookEndpointDeliveries",
    "AsyncWebhookEndpointDeliveries",
    "EventCatalogEntry",
    "Events",
    "AsyncEvents",
    "BillingSettings",
    "TenantSettings",
    "Organization",
    "AsyncOrganization",
    "OrganizationBilling",
    "AsyncOrganizationBilling",
    "BillingMetrics",
    "DunningFunnel",
    "Metrics",
    "AsyncMetrics",
    "AdvanceCycleResult",
    "WebhookSimulation",
    "Sandbox",
    "AsyncSandbox",
    # Webhooks helper + event catalog
    "Webhooks",
    "webhooks",
    "WebhookEvent",
    "WebhookEventInfo",
    "WEBHOOK_EVENT_TYPES",
    # Constants
    "BASE_URLS",
    "PUBLIC_ERROR_CODES",
    # Exceptions
    "NombaoneError",
    "APIError",
    "BadRequestError",
    "AuthenticationError",
    "PermissionDeniedError",
    "NotFoundError",
    "ConflictError",
    "ValidationError",
    "RateLimitError",
    "ServerError",
    "APIConnectionError",
    "APITimeoutError",
    "WebhookVerificationError",
]
