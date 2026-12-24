from __future__ import annotations

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str
    user_id: str | None = None
    history: list[dict[str, str]] = Field(default_factory=list)


class Source(BaseModel):
    content: str
    metadata: dict = Field(default_factory=dict)
    score: float = 0.0


class ChatResponse(BaseModel):
    answer: str
    sources: list[Source] = Field(default_factory=list)
    usage: dict = Field(default_factory=dict)
    latency: float = 0.0


class HealthResponse(BaseModel):
    status: str
    customer: str
    version: str
