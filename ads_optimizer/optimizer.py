from __future__ import annotations

from ads_optimizer.config import OptimizerConfig
from ads_optimizer.google_ads_client import GoogleAdsGateway
from ads_optimizer.models import BudgetRecommendation, CampaignPerformance, RecommendationAction


class DailyGoogleAdsOptimizer:
    def __init__(self, config: OptimizerConfig, gateway: GoogleAdsGateway) -> None:
        self.config = config
        self.gateway = gateway

    def run(self) -> list[BudgetRecommendation]:
        all_recommendations: list[BudgetRecommendation] = []
        for customer_id in self.config.customer_ids:
            performances = self.gateway.fetch_campaign_performance(customer_id, self.config.lookback_days)
            recommendations = [self._recommend_budget(perf) for perf in performances]
            all_recommendations.extend(recommendations)
            changes = [item for item in recommendations if item.has_change]
            if changes and not self.config.dry_run:
                self.gateway.apply_budget_recommendations(customer_id, changes, validate_only=True)
                self.gateway.apply_budget_recommendations(customer_id, changes, validate_only=False)
        return all_recommendations

    def _recommend_budget(self, perf: CampaignPerformance) -> BudgetRecommendation:
        policy = self.config.budget_policy
        metrics = {
            "daily_budget_micros": perf.daily_budget_micros,
            "average_daily_cost_micros": perf.average_daily_cost_micros,
            "utilization": round(perf.utilization, 4),
            "conversions": perf.conversions,
            "cpa_micros": perf.cpa_micros,
            "roas": perf.roas,
            "impressions": perf.impressions,
            "clicks": perf.clicks,
        }

        if not policy.enabled:
            return self._no_change(perf, "Budget policy is disabled.", metrics)
        if perf.conversions < policy.min_conversions:
            return self._no_change(perf, "Not enough conversions for a safe budget decision.", metrics)

        cpa_ok = self.config.target_cpa_micros is None or (
            perf.cpa_micros is not None and perf.cpa_micros <= self.config.target_cpa_micros
        )
        roas_ok = self.config.target_roas is None or (
            perf.roas is not None and perf.roas >= self.config.target_roas
        )

        if perf.utilization >= policy.high_utilization_threshold and cpa_ok and roas_ok:
            recommended = min(
                round(perf.daily_budget_micros * (1.0 + policy.max_increase_pct)),
                policy.max_daily_budget_micros,
            )
            return BudgetRecommendation(
                customer_id=perf.customer_id,
                campaign_id=perf.campaign_id,
                campaign_name=perf.campaign_name,
                budget_resource_name=perf.budget_resource_name,
                action=RecommendationAction.INCREASE_BUDGET,
                current_budget_micros=perf.daily_budget_micros,
                recommended_budget_micros=recommended,
                reason="Campaign is budget-constrained and meeting efficiency targets.",
                metrics=metrics,
            )

        if perf.utilization <= policy.low_utilization_threshold or not cpa_ok or not roas_ok:
            recommended = max(
                round(perf.daily_budget_micros * (1.0 - policy.max_decrease_pct)),
                policy.min_daily_budget_micros,
            )
            return BudgetRecommendation(
                customer_id=perf.customer_id,
                campaign_id=perf.campaign_id,
                campaign_name=perf.campaign_name,
                budget_resource_name=perf.budget_resource_name,
                action=RecommendationAction.DECREASE_BUDGET,
                current_budget_micros=perf.daily_budget_micros,
                recommended_budget_micros=recommended,
                reason="Campaign is under-utilizing budget or missing efficiency targets.",
                metrics=metrics,
            )

        return self._no_change(perf, "Campaign is within guardrails.", metrics)

    @staticmethod
    def _no_change(
        perf: CampaignPerformance, reason: str, metrics: dict[str, object]
    ) -> BudgetRecommendation:
        return BudgetRecommendation(
            customer_id=perf.customer_id,
            campaign_id=perf.campaign_id,
            campaign_name=perf.campaign_name,
            budget_resource_name=perf.budget_resource_name,
            action=RecommendationAction.NO_CHANGE,
            current_budget_micros=perf.daily_budget_micros,
            recommended_budget_micros=perf.daily_budget_micros,
            reason=reason,
            metrics=metrics,
        )
