from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any


class RecommendationAction(str, Enum):
    INCREASE_BUDGET = "increase_budget"
    DECREASE_BUDGET = "decrease_budget"
    NO_CHANGE = "no_change"


@dataclass(frozen=True)
class CampaignPerformance:
    customer_id: str
    campaign_id: int
    campaign_name: str
    campaign_status: str
    budget_resource_name: str
    daily_budget_micros: int
    cost_micros: int
    conversions: float
    conversion_value: float
    impressions: int
    clicks: int

    @property
    def average_daily_cost_micros(self) -> float:
        return float(self.cost_micros)

    @property
    def utilization(self) -> float:
        if self.daily_budget_micros <= 0:
            return 0.0
        return self.average_daily_cost_micros / float(self.daily_budget_micros)

    @property
    def cpa_micros(self) -> float | None:
        if self.conversions <= 0:
            return None
        return float(self.cost_micros) / self.conversions

    @property
    def roas(self) -> float | None:
        if self.cost_micros <= 0:
            return None
        return self.conversion_value / (float(self.cost_micros) / 1_000_000.0)


@dataclass(frozen=True)
class BudgetRecommendation:
    customer_id: str
    campaign_id: int
    campaign_name: str
    budget_resource_name: str
    action: RecommendationAction
    current_budget_micros: int
    recommended_budget_micros: int
    reason: str
    metrics: dict[str, Any]

    @property
    def has_change(self) -> bool:
        return self.action != RecommendationAction.NO_CHANGE and (
            self.current_budget_micros != self.recommended_budget_micros
        )
