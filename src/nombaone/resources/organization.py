"""Organization — settings and billing/dunning policy (configuration, not billing objects)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Optional, Union

from .._models import NOT_GIVEN, Kobo, NombaModel, NotGiven, RequestOptions
from ._base import AsyncAPIResource, SyncAPIResource

__all__ = [
    "BillingSettings",
    "TenantSettings",
    "Organization",
    "AsyncOrganization",
    "OrganizationBilling",
    "AsyncOrganizationBilling",
]


class BillingSettings(NombaModel):
    """Your org-wide billing + dunning policy.

    How hard and when the engine retries, payday bias, grace windows, and
    collection defaults.
    """

    #: Always ``"billing_settings"``.
    domain: str
    partial_collection_enabled: bool
    #: ``credit_next_cycle`` | ``none``.
    proration_credit_policy: str
    dunning_max_attempts: int
    dunning_intervals_hours: list[int] = []
    dunning_max_window_hours: int
    grace_period_hours: int
    #: Days of month treated as paydays (retries bias toward them).
    payday_days: list[int] = []
    payday_pull_forward_days: int
    payday_bias_enabled: bool
    #: ``charge_automatically`` | ``send_invoice``.
    default_collection_method: str
    comms_enabled: bool


class _PlatformFee(NombaModel):
    bps: Optional[int] = None
    min_in_kobo: Optional[Kobo] = None
    max_in_kobo: Optional[Kobo] = None


class _Grace(NombaModel):
    grace_period_hours: int
    dunning_max_attempts: int


class _Branding(NombaModel):
    display_name: Optional[str] = None
    support_email: Optional[str] = None
    logo_url: Optional[str] = None
    primary_color_hex: Optional[str] = None


class _TenantBilling(NombaModel):
    rate_limit_per_minute: Optional[int] = None
    monthly_request_quota: Optional[int] = None
    #: ``split_at_collection`` | ``collect_then_payout``.
    settlement_mode: str
    platform_fee: _PlatformFee
    grace: _Grace
    branding: _Branding


class _Webhook(NombaModel):
    url: Optional[str] = None
    signing_secret_prefix: Optional[str] = None
    configured: bool


class _NombaAccount(NombaModel):
    account_ref: Optional[str] = None
    status: Optional[str] = None


class TenantSettings(NombaModel):
    """Org-level configuration: limits, settlement mode, branding, webhook + Nomba account status."""

    #: Always ``"organization"``.
    domain: str
    billing: _TenantBilling
    webhook: _Webhook
    nomba_account: _NombaAccount


class OrganizationBilling(SyncAPIResource):
    """Billing + dunning policy under ``/organization/billing``."""

    def retrieve(self, *, options: Optional[RequestOptions] = None) -> BillingSettings:
        """Read the org's billing + dunning policy."""
        return self._client._request(
            "get", "/organization/billing", cast_to=BillingSettings, options=options
        )

    def update(
        self,
        *,
        partial_collection_enabled: Union[bool, NotGiven] = NOT_GIVEN,
        proration_credit_policy: Union[str, NotGiven] = NOT_GIVEN,
        dunning_max_attempts: Union[int, NotGiven] = NOT_GIVEN,
        dunning_intervals_hours: Union[list[int], NotGiven] = NOT_GIVEN,
        dunning_max_window_hours: Union[int, NotGiven] = NOT_GIVEN,
        grace_period_hours: Union[int, NotGiven] = NOT_GIVEN,
        payday_days: Union[list[int], NotGiven] = NOT_GIVEN,
        payday_pull_forward_days: Union[int, NotGiven] = NOT_GIVEN,
        payday_bias_enabled: Union[bool, NotGiven] = NOT_GIVEN,
        default_collection_method: Union[str, NotGiven] = NOT_GIVEN,
        comms_enabled: Union[bool, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> BillingSettings:
        """Update the billing policy. PUT semantics, but only supplied keys change.

        Example::

            nombaone.organization.billing.update(
                payday_bias_enabled=True, payday_days=[25, 28, 30],
            )
        """
        return self._client._request(
            "put",
            "/organization/billing",
            cast_to=BillingSettings,
            body=_billing_body(
                partial_collection_enabled,
                proration_credit_policy,
                dunning_max_attempts,
                dunning_intervals_hours,
                dunning_max_window_hours,
                grace_period_hours,
                payday_days,
                payday_pull_forward_days,
                payday_bias_enabled,
                default_collection_method,
                comms_enabled,
            ),
            options=options,
        )


class AsyncOrganizationBilling(AsyncAPIResource):
    """Billing + dunning policy (async)."""

    async def retrieve(self, *, options: Optional[RequestOptions] = None) -> BillingSettings:
        """Read the org's billing + dunning policy. See :meth:`OrganizationBilling.retrieve`."""
        return await self._client._request(
            "get", "/organization/billing", cast_to=BillingSettings, options=options
        )

    async def update(
        self,
        *,
        partial_collection_enabled: Union[bool, NotGiven] = NOT_GIVEN,
        proration_credit_policy: Union[str, NotGiven] = NOT_GIVEN,
        dunning_max_attempts: Union[int, NotGiven] = NOT_GIVEN,
        dunning_intervals_hours: Union[list[int], NotGiven] = NOT_GIVEN,
        dunning_max_window_hours: Union[int, NotGiven] = NOT_GIVEN,
        grace_period_hours: Union[int, NotGiven] = NOT_GIVEN,
        payday_days: Union[list[int], NotGiven] = NOT_GIVEN,
        payday_pull_forward_days: Union[int, NotGiven] = NOT_GIVEN,
        payday_bias_enabled: Union[bool, NotGiven] = NOT_GIVEN,
        default_collection_method: Union[str, NotGiven] = NOT_GIVEN,
        comms_enabled: Union[bool, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> BillingSettings:
        """Update the billing policy. See :meth:`OrganizationBilling.update`."""
        return await self._client._request(
            "put",
            "/organization/billing",
            cast_to=BillingSettings,
            body=_billing_body(
                partial_collection_enabled,
                proration_credit_policy,
                dunning_max_attempts,
                dunning_intervals_hours,
                dunning_max_window_hours,
                grace_period_hours,
                payday_days,
                payday_pull_forward_days,
                payday_bias_enabled,
                default_collection_method,
                comms_enabled,
            ),
            options=options,
        )


class Organization(SyncAPIResource):
    """Organization settings — configuration, not a billing object."""

    def __init__(self, client) -> None:  # type: ignore[no-untyped-def]
        super().__init__(client)
        #: Billing + dunning policy.
        self.billing = OrganizationBilling(client)

    def retrieve(self, *, options: Optional[RequestOptions] = None) -> TenantSettings:
        """Read org-level settings (limits, settlement mode, branding, statuses)."""
        return self._client._request(
            "get", "/organization", cast_to=TenantSettings, options=options
        )

    def update(
        self,
        *,
        monthly_request_quota: Union[int, NotGiven] = NOT_GIVEN,
        settlement_mode: Union[str, NotGiven] = NOT_GIVEN,
        branding: Union[Mapping[str, str], NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> TenantSettings:
        """Update tenant-editable settings. At least one field is required.

        Args:
            settlement_mode: ``split_at_collection`` | ``collect_then_payout``.
            branding: A mapping with camelCase keys ``displayName``,
                ``supportEmail``, ``logoUrl``, ``primaryColorHex``.
        """
        return self._client._request(
            "put",
            "/organization",
            cast_to=TenantSettings,
            body={
                "monthlyRequestQuota": monthly_request_quota,
                "settlementMode": settlement_mode,
                "branding": branding,
            },
            options=options,
        )


class AsyncOrganization(AsyncAPIResource):
    """Organization settings (async)."""

    def __init__(self, client) -> None:  # type: ignore[no-untyped-def]
        super().__init__(client)
        #: Billing + dunning policy.
        self.billing = AsyncOrganizationBilling(client)

    async def retrieve(self, *, options: Optional[RequestOptions] = None) -> TenantSettings:
        """Read org-level settings. See :meth:`Organization.retrieve`."""
        return await self._client._request(
            "get", "/organization", cast_to=TenantSettings, options=options
        )

    async def update(
        self,
        *,
        monthly_request_quota: Union[int, NotGiven] = NOT_GIVEN,
        settlement_mode: Union[str, NotGiven] = NOT_GIVEN,
        branding: Union[Mapping[str, str], NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> TenantSettings:
        """Update tenant-editable settings. See :meth:`Organization.update`."""
        return await self._client._request(
            "put",
            "/organization",
            cast_to=TenantSettings,
            body={
                "monthlyRequestQuota": monthly_request_quota,
                "settlementMode": settlement_mode,
                "branding": branding,
            },
            options=options,
        )


def _billing_body(
    partial_collection_enabled: Union[bool, NotGiven],
    proration_credit_policy: Union[str, NotGiven],
    dunning_max_attempts: Union[int, NotGiven],
    dunning_intervals_hours: Union[list[int], NotGiven],
    dunning_max_window_hours: Union[int, NotGiven],
    grace_period_hours: Union[int, NotGiven],
    payday_days: Union[list[int], NotGiven],
    payday_pull_forward_days: Union[int, NotGiven],
    payday_bias_enabled: Union[bool, NotGiven],
    default_collection_method: Union[str, NotGiven],
    comms_enabled: Union[bool, NotGiven],
) -> Mapping[str, object]:
    return {
        "partialCollectionEnabled": partial_collection_enabled,
        "prorationCreditPolicy": proration_credit_policy,
        "dunningMaxAttempts": dunning_max_attempts,
        "dunningIntervalsHours": dunning_intervals_hours,
        "dunningMaxWindowHours": dunning_max_window_hours,
        "gracePeriodHours": grace_period_hours,
        "paydayDays": payday_days,
        "paydayPullForwardDays": payday_pull_forward_days,
        "paydayBiasEnabled": payday_bias_enabled,
        "defaultCollectionMethod": default_collection_method,
        "commsEnabled": comms_enabled,
    }
