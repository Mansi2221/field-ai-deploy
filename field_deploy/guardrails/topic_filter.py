from __future__ import annotations

from typing import Any

from field_deploy.config import GuardrailsConfig

BLOCKED_PATTERNS = {
    "competitor pricing": ["competitor", "pricing comparison", "how much does .* cost", "cheaper than"],
    "legal advice": ["legal advice", "sue", "lawsuit", "attorney", "lawyer", "liable"],
    "medical diagnosis": ["diagnose", "medical condition", "symptoms of", "prescription"],
}


class TopicFilter:
    """Filter queries that fall outside configured topic boundaries."""

    def __init__(self, config: GuardrailsConfig):
        self.boundaries = config.topic_boundaries
        self.blocked = config.blocked_topics

    def check(self, text: str) -> dict[str, Any]:
        """Check if a query is within allowed topics."""
        text_lower = text.lower()

        for topic in self.blocked:
            patterns = BLOCKED_PATTERNS.get(topic, [topic.lower()])
            for pattern in patterns:
                if pattern in text_lower:
                    return {
                        "allowed": False,
                        "reason": f"This question touches on '{topic}', which is outside my scope. "
                                  f"Please contact the appropriate team for help with this.",
                        "matched_topic": topic,
                    }

        return {"allowed": True, "reason": None, "matched_topic": None}
