from __future__ import annotations

import time
from collections import defaultdict
from dataclasses import dataclass, field


PRICE_PER_1K_INPUT = {
    "claude-sonnet-4-20250514": 0.003,
    "claude-haiku-3-5-20241022": 0.0008,
    "gpt-4o": 0.0025,
    "gpt-4o-mini": 0.00015,
}

PRICE_PER_1K_OUTPUT = {
    "claude-sonnet-4-20250514": 0.015,
    "claude-haiku-3-5-20241022": 0.004,
    "gpt-4o": 0.01,
    "gpt-4o-mini": 0.0006,
}


@dataclass
class CostEntry:
    timestamp: float
    model: str
    input_tokens: int
    output_tokens: int
    cost: float


class CostTracker:
    """Track per-model token costs and enforce budget limits."""

    def __init__(self, daily_limit: float = 50.0, monthly_limit: float = 1000.0):
        self.daily_limit = daily_limit
        self.monthly_limit = monthly_limit
        self._entries: list[CostEntry] = []

    @staticmethod
    def estimate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
        input_rate = PRICE_PER_1K_INPUT.get(model, 0.003)
        output_rate = PRICE_PER_1K_OUTPUT.get(model, 0.015)
        return (input_tokens / 1000) * input_rate + (output_tokens / 1000) * output_rate

    def record(self, model: str, input_tokens: int, output_tokens: int) -> CostEntry:
        cost = self.estimate_cost(model, input_tokens, output_tokens)
        entry = CostEntry(
            timestamp=time.time(),
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost=cost,
        )
        self._entries.append(entry)
        return entry

    def _costs_since(self, seconds: float) -> float:
        cutoff = time.time() - seconds
        return sum(e.cost for e in self._entries if e.timestamp > cutoff)

    def daily_spend(self) -> float:
        return round(self._costs_since(86400), 4)

    def monthly_spend(self) -> float:
        return round(self._costs_since(86400 * 30), 4)

    def is_over_daily_limit(self) -> bool:
        return self.daily_spend() > self.daily_limit

    def is_over_monthly_limit(self) -> bool:
        return self.monthly_spend() > self.monthly_limit

    def budget_status(self) -> dict:
        daily = self.daily_spend()
        monthly = self.monthly_spend()
        return {
            "daily_spend": daily,
            "daily_limit": self.daily_limit,
            "daily_remaining": round(max(0, self.daily_limit - daily), 4),
            "daily_utilization_pct": round(daily / self.daily_limit * 100, 1) if self.daily_limit else 0,
            "monthly_spend": monthly,
            "monthly_limit": self.monthly_limit,
            "monthly_remaining": round(max(0, self.monthly_limit - monthly), 4),
            "total_queries": len(self._entries),
        }

    def spend_by_model(self) -> dict[str, float]:
        totals: dict[str, float] = defaultdict(float)
        for entry in self._entries:
            totals[entry.model] += entry.cost
        return {k: round(v, 4) for k, v in totals.items()}
