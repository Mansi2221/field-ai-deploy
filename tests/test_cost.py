from __future__ import annotations

import time

from field_deploy.monitor.cost import CostTracker


def test_estimate_known_model():
    cost = CostTracker.estimate_cost("claude-sonnet-4-20250514", 1000, 500)
    assert cost == 0.003 + 0.5 * 0.015


def test_estimate_unknown_model_uses_defaults():
    cost = CostTracker.estimate_cost("unknown-model", 1000, 1000)
    assert cost == 0.003 + 0.015


def test_record_and_daily_spend():
    tracker = CostTracker(daily_limit=10.0)
    tracker.record("claude-sonnet-4-20250514", 2000, 1000)
    assert tracker.daily_spend() > 0


def test_budget_status_fields():
    tracker = CostTracker(daily_limit=50.0, monthly_limit=1000.0)
    tracker.record("gpt-4o-mini", 5000, 2000)
    status = tracker.budget_status()
    assert "daily_spend" in status
    assert "daily_remaining" in status
    assert "monthly_spend" in status
    assert status["total_queries"] == 1


def test_over_daily_limit():
    tracker = CostTracker(daily_limit=0.001)
    tracker.record("claude-sonnet-4-20250514", 10000, 5000)
    assert tracker.is_over_daily_limit()


def test_under_daily_limit():
    tracker = CostTracker(daily_limit=1000.0)
    tracker.record("gpt-4o-mini", 100, 100)
    assert not tracker.is_over_daily_limit()


def test_spend_by_model():
    tracker = CostTracker()
    tracker.record("gpt-4o", 1000, 500)
    tracker.record("gpt-4o", 1000, 500)
    tracker.record("gpt-4o-mini", 2000, 1000)
    by_model = tracker.spend_by_model()
    assert "gpt-4o" in by_model
    assert "gpt-4o-mini" in by_model
    assert by_model["gpt-4o"] > by_model["gpt-4o-mini"]


def test_empty_tracker():
    tracker = CostTracker()
    assert tracker.daily_spend() == 0
    assert tracker.monthly_spend() == 0
    assert not tracker.is_over_daily_limit()
    status = tracker.budget_status()
    assert status["total_queries"] == 0
