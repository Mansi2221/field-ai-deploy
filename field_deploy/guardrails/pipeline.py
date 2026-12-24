from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from field_deploy.config import FieldDeployConfig
from field_deploy.guardrails.pii import PIIRedactor
from field_deploy.guardrails.topic_filter import TopicFilter
from field_deploy.guardrails.cost_guard import CostGuard

logger = logging.getLogger(__name__)


@dataclass
class GuardrailResult:
    passed: bool
    original_input: str
    sanitized_input: str
    blocked_reason: str | None = None
    pii_found: list[dict[str, Any]] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)


class GuardrailPipeline:
    """Run input through all configured guardrails before RAG query."""

    def __init__(self, config: FieldDeployConfig):
        self.config = config
        self.pii_redactor = PIIRedactor(config.guardrails)
        self.topic_filter = TopicFilter(config.guardrails)
        self.cost_guard = CostGuard(config.guardrails, config.monitoring)

    def check_input(self, text: str, user_id: str | None = None) -> GuardrailResult:
        """Run all guardrails on user input. Returns sanitized input or block."""
        result = GuardrailResult(
            passed=True,
            original_input=text,
            sanitized_input=text,
        )

        # Rate limiting
        if not self.cost_guard.check_rate_limit(user_id):
            result.passed = False
            result.blocked_reason = "Rate limit exceeded. Please try again later."
            return result

        # PII redaction
        if self.config.guardrails.pii_redaction:
            sanitized, entities = self.pii_redactor.redact(text)
            if entities:
                result.sanitized_input = sanitized
                result.pii_found = entities
                result.flags.append("pii_redacted")
                logger.info(f"Redacted {len(entities)} PII entities from input")

        # Topic filtering
        topic_result = self.topic_filter.check(result.sanitized_input)
        if not topic_result["allowed"]:
            result.passed = False
            result.blocked_reason = topic_result["reason"]
            result.flags.append("topic_blocked")
            return result

        # Cost check
        if not self.cost_guard.check_budget():
            result.passed = False
            result.blocked_reason = "Daily cost limit reached. Contact your administrator."
            result.flags.append("cost_exceeded")
            return result

        return result

    def check_output(self, text: str) -> str:
        """Redact PII from model output before returning to user."""
        if self.config.guardrails.pii_redaction:
            sanitized, _ = self.pii_redactor.redact(text)
            return sanitized
        return text
