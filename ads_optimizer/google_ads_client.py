from __future__ import annotations

from datetime import date, timedelta
from typing import TYPE_CHECKING, Iterable

if TYPE_CHECKING:
    from google.ads.googleads.client import GoogleAdsClient

from ads_optimizer.models import BudgetRecommendation, CampaignPerformance


class GoogleAdsGateway:
    """Thin adapter around the Google Ads API client."""

    def __init__(self, client: "GoogleAdsClient | None" = None) -> None:
        if client is None:
            from google.ads.googleads.client import GoogleAdsClient

            client = GoogleAdsClient.load_from_storage(version="v19")
        self.client = client

    def fetch_campaign_performance(
        self, customer_id: str, lookback_days: int
    ) -> list[CampaignPerformance]:
        end_date = date.today() - timedelta(days=1)
        start_date = end_date - timedelta(days=lookback_days - 1)
        query = f"""
            SELECT
              campaign.id,
              campaign.name,
              campaign.status,
              campaign_budget.resource_name,
              campaign_budget.amount_micros,
              metrics.cost_micros,
              metrics.conversions,
              metrics.conversions_value,
              metrics.impressions,
              metrics.clicks
            FROM campaign
            WHERE segments.date BETWEEN '{start_date.isoformat()}' AND '{end_date.isoformat()}'
              AND campaign.status = 'ENABLED'
              AND campaign_budget.status = 'ENABLED'
        """
        service = self.client.get_service("GoogleAdsService")
        rows = service.search(customer_id=self._normalize_customer_id(customer_id), query=query)
        campaigns: dict[int, CampaignPerformance] = {}
        for row in rows:
            campaign_id = int(row.campaign.id)
            current = campaigns.get(campaign_id)
            daily_budget_micros = int(row.campaign_budget.amount_micros)
            perf = CampaignPerformance(
                customer_id=self._normalize_customer_id(customer_id),
                campaign_id=campaign_id,
                campaign_name=str(row.campaign.name),
                campaign_status=str(row.campaign.status.name),
                budget_resource_name=str(row.campaign_budget.resource_name),
                daily_budget_micros=daily_budget_micros,
                cost_micros=int(row.metrics.cost_micros) // max(lookback_days, 1),
                conversions=float(row.metrics.conversions),
                conversion_value=float(row.metrics.conversions_value),
                impressions=int(row.metrics.impressions),
                clicks=int(row.metrics.clicks),
            )
            if current is None:
                campaigns[campaign_id] = perf
            else:
                campaigns[campaign_id] = CampaignPerformance(
                    customer_id=perf.customer_id,
                    campaign_id=perf.campaign_id,
                    campaign_name=perf.campaign_name,
                    campaign_status=perf.campaign_status,
                    budget_resource_name=perf.budget_resource_name,
                    daily_budget_micros=perf.daily_budget_micros,
                    cost_micros=current.cost_micros + perf.cost_micros,
                    conversions=current.conversions + perf.conversions,
                    conversion_value=current.conversion_value + perf.conversion_value,
                    impressions=current.impressions + perf.impressions,
                    clicks=current.clicks + perf.clicks,
                )
        return list(campaigns.values())

    def apply_budget_recommendations(
        self,
        customer_id: str,
        recommendations: Iterable[BudgetRecommendation],
        *,
        validate_only: bool,
    ) -> None:
        operations = []
        campaign_budget_operation_type = self.client.get_type("CampaignBudgetOperation")
        for recommendation in recommendations:
            if not recommendation.has_change:
                continue
            operation = campaign_budget_operation_type()
            budget = operation.update
            budget.resource_name = recommendation.budget_resource_name
            budget.amount_micros = recommendation.recommended_budget_micros
            self.client.copy_from(
                operation.update_mask,
                self.client.get_type("FieldMask")(paths=["amount_micros"]),
            )
            operations.append(operation)

        if not operations:
            return

        service = self.client.get_service("CampaignBudgetService")
        try:
            service.mutate_campaign_budgets(
                customer_id=self._normalize_customer_id(customer_id),
                operations=operations,
                partial_failure=True,
                validate_only=validate_only,
            )
        except Exception as exc:
            failure = getattr(exc, "failure", None)
            errors = getattr(failure, "errors", [])
            message = "; ".join(error.message for error in errors) or str(exc)
            raise RuntimeError(f"Google Ads mutation failed: {message}") from exc

    @staticmethod
    def _normalize_customer_id(customer_id: str) -> str:
        return customer_id.replace("-", "").strip()
