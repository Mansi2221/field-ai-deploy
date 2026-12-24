import pytest

from field_deploy.guardrails.pii import PIIRedactor
from field_deploy.guardrails.topic_filter import TopicFilter
from field_deploy.guardrails.cost_guard import CostGuard
from field_deploy.config import GuardrailsConfig, MonitoringConfig


@pytest.fixture
def guardrails_config():
    return GuardrailsConfig(
        pii_entities=["EMAIL", "PHONE", "SSN"],
        blocked_topics=["competitor pricing", "legal advice"],
    )


@pytest.fixture
def monitoring_config():
    return MonitoringConfig()


class TestPIIRedactor:
    def test_redacts_email(self, guardrails_config):
        redactor = PIIRedactor(guardrails_config)
        text = "Contact me at john@example.com for details"
        result, entities = redactor.redact(text)
        assert "[EMAIL_REDACTED]" in result
        assert "john@example.com" not in result
        assert len(entities) == 1
        assert entities[0]["type"] == "EMAIL"

    def test_redacts_phone(self, guardrails_config):
        redactor = PIIRedactor(guardrails_config)
        text = "Call me at 555-123-4567"
        result, entities = redactor.redact(text)
        assert "[PHONE_REDACTED]" in result

    def test_redacts_ssn(self, guardrails_config):
        redactor = PIIRedactor(guardrails_config)
        text = "My SSN is 123-45-6789"
        result, entities = redactor.redact(text)
        assert "[SSN_REDACTED]" in result
        assert "123-45-6789" not in result

    def test_no_pii_unchanged(self, guardrails_config):
        redactor = PIIRedactor(guardrails_config)
        text = "What are your business hours?"
        result, entities = redactor.redact(text)
        assert result == text
        assert len(entities) == 0

    def test_multiple_entities(self, guardrails_config):
        redactor = PIIRedactor(guardrails_config)
        text = "Email john@test.com or call 555-999-0000"
        result, entities = redactor.redact(text)
        assert "[EMAIL_REDACTED]" in result
        assert "[PHONE_REDACTED]" in result
        assert len(entities) == 2


class TestTopicFilter:
    def test_allows_on_topic(self, guardrails_config):
        filt = TopicFilter(guardrails_config)
        result = filt.check("What is your return policy?")
        assert result["allowed"] is True

    def test_blocks_competitor_pricing(self, guardrails_config):
        filt = TopicFilter(guardrails_config)
        result = filt.check("How much does the competitor charge?")
        assert result["allowed"] is False
        assert "competitor pricing" in result["matched_topic"]

    def test_blocks_legal_advice(self, guardrails_config):
        filt = TopicFilter(guardrails_config)
        result = filt.check("Can I sue the company?")
        assert result["allowed"] is False


class TestCostGuard:
    def test_rate_limit_allows_normal(self, guardrails_config, monitoring_config):
        guard = CostGuard(guardrails_config, monitoring_config)
        assert guard.check_rate_limit("user1") is True

    def test_rate_limit_blocks_excess(self, guardrails_config, monitoring_config):
        guardrails_config.rate_limit.requests_per_minute = 2
        guard = CostGuard(guardrails_config, monitoring_config)
        assert guard.check_rate_limit("user1") is True
        assert guard.check_rate_limit("user1") is True
        assert guard.check_rate_limit("user1") is False

    def test_budget_check(self, guardrails_config, monitoring_config):
        guard = CostGuard(guardrails_config, monitoring_config)
        assert guard.check_budget() is True
        guard._daily_cost = 999.0
        assert guard.check_budget() is False

    def test_record_cost(self, guardrails_config, monitoring_config):
        guard = CostGuard(guardrails_config, monitoring_config)
        cost = guard.record_cost("claude-sonnet-4-20250514", 1000, 500)
        assert cost > 0
        assert guard._daily_cost == cost
