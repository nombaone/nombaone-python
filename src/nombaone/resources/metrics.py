"""Metrics — MRR, churn, and the dunning funnel."""

from __future__ import annotations

from typing import Optional, Union

from .._models import NOT_GIVEN, Kobo, NombaModel, NotGiven, RequestOptions
from ._base import AsyncAPIResource, SyncAPIResource

__all__ = ["BillingMetrics", "DunningFunnel", "Metrics", "AsyncMetrics"]


class DunningFunnel(NombaModel):
    """Recovery funnel counts inside a metrics window."""

    scheduled: int
    attempting: int
    card_update_required: int
    rescheduled: int
    succeeded: int
    exhausted: int


class BillingMetrics(NombaModel):
    """Billing KPIs, computed from the ledger on read — never stored, never stale."""

    #: Always ``"billing_metrics"``.
    domain: str
    #: Monthly recurring revenue, integer kobo.
    mrr_in_kobo: Kobo
    active_count: int
    voluntary_churn: int
    involuntary_churn: int
    failed_charge_rate: float
    dunning_recovery_rate: float
    dunning_funnel: DunningFunnel
    window_from: str
    window_to: str


class Metrics(SyncAPIResource):
    """Metrics — MRR, churn, and the dunning funnel."""

    def billing(
        self,
        *,
        from_: Union[str, NotGiven] = NOT_GIVEN,
        to: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> BillingMetrics:
        """Billing KPIs over a window (defaults to a recent window server-side).

        Args:
            from_: ISO-8601 date-time, start of the window (wire param ``from``).
            to: ISO-8601 date-time, end of the window.

        Example::

            metrics = nombaone.metrics.billing()
            print(f"MRR ₦{metrics.mrr_in_kobo / 100}")
        """
        return self._client._request(
            "get",
            "/metrics/billing",
            cast_to=BillingMetrics,
            query={"from": from_, "to": to},
            options=options,
        )


class AsyncMetrics(AsyncAPIResource):
    """Metrics — MRR, churn, and the dunning funnel (async)."""

    async def billing(
        self,
        *,
        from_: Union[str, NotGiven] = NOT_GIVEN,
        to: Union[str, NotGiven] = NOT_GIVEN,
        options: Optional[RequestOptions] = None,
    ) -> BillingMetrics:
        """Billing KPIs over a window. See :meth:`Metrics.billing`."""
        return await self._client._request(
            "get",
            "/metrics/billing",
            cast_to=BillingMetrics,
            query={"from": from_, "to": to},
            options=options,
        )
