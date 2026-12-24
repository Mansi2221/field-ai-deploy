from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field


def _resolve_env_vars(value: str) -> str:
    """Replace ${VAR} placeholders with environment variable values."""
    def replacer(match):
        var_name = match.group(1)
        env_val = os.environ.get(var_name)
        if env_val is None:
            raise ValueError(f"Environment variable {var_name} is not set")
        return env_val
    return re.sub(r"\$\{(\w+)}", replacer, value)


def _resolve_recursive(obj: Any) -> Any:
    if isinstance(obj, str):
        return _resolve_env_vars(obj)
    if isinstance(obj, dict):
        return {k: _resolve_recursive(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_resolve_recursive(item) for item in obj]
    return obj


class BrandingConfig(BaseModel):
    primary_color: str = "#1a365d"
    logo_url: str = ""
    welcome_message: str = "How can I help you today?"


class CustomerConfig(BaseModel):
    name: str
    branding: BrandingConfig = BrandingConfig()


class LLMConfig(BaseModel):
    provider: str = "anthropic"
    model: str = "claude-sonnet-4-20250514"
    temperature: float = 0.1
    max_tokens: int = 2048


class EmbeddingConfig(BaseModel):
    provider: str = "openai"
    model: str = "text-embedding-3-small"
    dimensions: int = 1536


class VectorStoreConfig(BaseModel):
    provider: str = "qdrant"
    collection: str = "customer_docs"
    url: str | None = None


class AIConfig(BaseModel):
    llm: LLMConfig = LLMConfig()
    embedding: EmbeddingConfig = EmbeddingConfig()
    vector_store: VectorStoreConfig = VectorStoreConfig()


class RetrievalConfig(BaseModel):
    top_k: int = 5
    rerank: bool = True
    rerank_model: str = "cohere"
    hybrid_search: bool = True
    similarity_threshold: float = 0.7


class RateLimitConfig(BaseModel):
    requests_per_minute: int = 30
    tokens_per_minute: int = 100_000


class GuardrailsConfig(BaseModel):
    pii_redaction: bool = True
    pii_entities: list[str] = Field(
        default_factory=lambda: ["PERSON", "EMAIL", "PHONE", "SSN"]
    )
    topic_boundaries: list[str] = Field(default_factory=list)
    blocked_topics: list[str] = Field(default_factory=list)
    max_cost_per_query: float = 0.05
    rate_limit: RateLimitConfig = RateLimitConfig()


class CostAlertConfig(BaseModel):
    daily_limit: float = 50.0
    monthly_limit: float = 1000.0
    alert_webhook: str | None = None


class AuditConfig(BaseModel):
    enabled: bool = True
    retention_days: int = 90


class MonitoringConfig(BaseModel):
    log_queries: bool = True
    log_level: str = "INFO"
    metrics_port: int = 9090
    cost_alerts: CostAlertConfig = CostAlertConfig()
    audit: AuditConfig = AuditConfig()


class ServerConfig(BaseModel):
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])
    workers: int = 4


class DataSourceConfig(BaseModel):
    type: str
    path: str | None = None
    connection: str | None = None
    query: str | None = None
    url: str | None = None
    auth: str | None = None
    chunk_size: int = 1000
    chunk_overlap: int = 200
    text_columns: list[str] | None = None
    metadata_columns: list[str] | None = None


class FieldDeployConfig(BaseModel):
    customer: CustomerConfig
    data_sources: list[DataSourceConfig]
    ai: AIConfig = AIConfig()
    retrieval: RetrievalConfig = RetrievalConfig()
    guardrails: GuardrailsConfig = GuardrailsConfig()
    monitoring: MonitoringConfig = MonitoringConfig()
    server: ServerConfig = ServerConfig()


def load_config(path: str | Path) -> FieldDeployConfig:
    """Load and validate a customer config YAML file."""
    path = Path(path)
    with open(path) as f:
        raw = yaml.safe_load(f)

    resolved = _resolve_recursive(raw)
    return FieldDeployConfig(**resolved)
