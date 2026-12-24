from __future__ import annotations

import time
from collections import defaultdict

from field_deploy.config import GuardrailsConfig, MonitoringConfig

MODEL_COSTS_PER_1K = {
    "claude-sonnet-4-20250514": {"input": 0.003, "output": 0.015},
    "claude-haiku-4-20250514": {"input": 0.00025, "output": 0.00125},
    "gpt-4o": {"input": 0.005, "output": 0.015},
    "gpt-4o-mini": {"input": 0.00015, "output": 0.0006},
}


class CostGuard:
    """Track and enforce cost and rate limits."""

    def __init__(self, guardrails: GuardrailsConfig, monitoring: MonitoringConfig):
        self.max_cost_per_query = guardrails.max_cost_per_query
        self.rpm_limit = guardrails.rate_limit.requests_per_minute
        self.daily_limit = monitoring.cost_alerts.daily_limit
        self._daily_cost = 0.0
        self._daily_reset = time.time()
        self._request_log: dict[str, list[float]] = defaultdict(list)

    def check_rate_limit(self, user_id: str | None = None) -> bool:
        """Check if user is within rate limits."""
        key = user_id or "global"
        now = time.time()
        window_start = now - 60

        self._request_log[key] = [
            t for t in self._request_log[key] if t > window_start
        ]

        if len(self._request_log[key]) >= self.rpm_limit:
            return False

        self._request_log[key].append(now)
        return True

    def check_budget(self) -> bool:
        """Check if daily cost limit has been reached."""
        now = time.time()
        if now - self._daily_reset > 86400:
            self._daily_cost = 0.0
            self._daily_reset = now

        return self._daily_cost < self.daily_limit

    def record_cost(self, model: str, input_tokens: int, output_tokens: int) -> float:
        """Record cost of a query and return the amount."""
        costs = MODEL_COSTS_PER_1K.get(model, {"input": 0.003, "output": 0.015})
        cost = (input_tokens / 1000 * costs["input"]) + (output_tokens / 1000 * costs["output"])
        self._daily_cost += cost
        return cost

    def estimate_cost(self, model: str, input_tokens: int, max_output_tokens: int) -> float:
        """Estimate the maximum cost of a query before running it."""
        costs = MODEL_COSTS_PER_1K.get(model, {"input": 0.003, "output": 0.015})
        return (input_tokens / 1000 * costs["input"]) + (max_output_tokens / 1000 * costs["output"])
