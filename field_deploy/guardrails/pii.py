from __future__ import annotations

import re
from typing import Any

from field_deploy.config import GuardrailsConfig

PATTERNS = {
    "EMAIL": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"),
    "PHONE": re.compile(r"\b(?:\+1[-.\s]?)?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}\b"),
    "SSN": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "CREDIT_CARD": re.compile(r"\b(?:\d{4}[-\s]?){3}\d{4}\b"),
    "IP_ADDRESS": re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
}


class PIIRedactor:
    """Detect and redact personally identifiable information from text."""

    def __init__(self, config: GuardrailsConfig):
        self.entities = set(config.pii_entities)
        self._ner_model = None

    def redact(self, text: str) -> tuple[str, list[dict[str, Any]]]:
        """Redact PII from text. Returns (redacted_text, found_entities)."""
        found = []
        redacted = text

        # Regex-based detection
        for entity_type, pattern in PATTERNS.items():
            if entity_type not in self.entities:
                continue
            for match in pattern.finditer(redacted):
                found.append({
                    "type": entity_type,
                    "value": match.group(),
                    "start": match.start(),
                    "end": match.end(),
                })

        # Replace matches (reverse order to preserve positions)
        for entity in sorted(found, key=lambda e: e["start"], reverse=True):
            placeholder = f"[{entity['type']}_REDACTED]"
            redacted = redacted[: entity["start"]] + placeholder + redacted[entity["end"] :]

        # NER-based detection for PERSON entities
        if "PERSON" in self.entities:
            redacted, person_entities = self._redact_persons(redacted)
            found.extend(person_entities)

        return redacted, found

    def _redact_persons(self, text: str) -> tuple[str, list[dict[str, Any]]]:
        """Use spaCy NER to detect person names."""
        try:
            if self._ner_model is None:
                import spacy
                self._ner_model = spacy.load("en_core_web_sm")

            doc = self._ner_model(text)
            entities = []
            for ent in reversed(doc.ents):
                if ent.label_ == "PERSON":
                    entities.append({
                        "type": "PERSON",
                        "value": ent.text,
                        "start": ent.start_char,
                        "end": ent.end_char,
                    })
                    text = text[: ent.start_char] + "[PERSON_REDACTED]" + text[ent.end_char :]
            return text, entities
        except (ImportError, OSError):
            return text, []
