from ads_optimizer.config import BudgetPolicy, OptimizerConfig
from ads_optimizer.models import CampaignPerformance, RecommendationAction
from ads_optimizer.optimizer import DailyGoogleAdsOptimizer


class FakeGateway:
    def fetch_campaign_performance(self, customer_id, lookback_days):
        return []


def make_optimizer() -> DailyGoogleAdsOptimizer:
    config = OptimizerConfig(
        customer_ids=["1234567890"],
        target_cpa_micros=50_000_000,
        budget_policy=BudgetPolicy(min_conversions=3),
    )
    return DailyGoogleAdsOptimizer(config=config, gateway=FakeGateway())


def make_perf(**overrides):
    values = {
        "customer_id": "1234567890",
        "campaign_id": 1,
        "campaign_name": "Brand",
        "campaign_status": "ENABLED",
        "budget_resource_name": "customers/1234567890/campaignBudgets/1",
        "daily_budget_micros": 100_000_000,
        "cost_micros": 95_000_000,
        "conversions": 5.0,
        "conversion_value": 1000.0,
        "impressions": 1000,
        "clicks": 100,
    }
    values.update(overrides)
    return CampaignPerformance(**values)


def test_recommends_budget_increase_for_efficient_constrained_campaign():
    recommendation = make_optimizer()._recommend_budget(make_perf())

    assert recommendation.action == RecommendationAction.INCREASE_BUDGET
    assert recommendation.recommended_budget_micros == 115_000_000


def test_recommends_budget_decrease_for_inefficient_campaign():
    recommendation = make_optimizer()._recommend_budget(
        make_perf(cost_micros=300_000_000, conversions=3.0)
    )

    assert recommendation.action == RecommendationAction.DECREASE_BUDGET
    assert recommendation.recommended_budget_micros == 90_000_000


def test_no_change_when_conversion_volume_is_too_low():
    recommendation = make_optimizer()._recommend_budget(make_perf(conversions=1.0))

    assert recommendation.action == RecommendationAction.NO_CHANGE
