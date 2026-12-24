from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from field_deploy.api.models import ChatRequest, ChatResponse, HealthResponse, Source
from field_deploy.config import load_config
from field_deploy.guardrails import GuardrailPipeline
from field_deploy.monitor.metrics import MetricsCollector
from field_deploy.rag import RAGEngine

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    config = load_config(app.state.config_path)
    app.state.config = config
    app.state.rag = RAGEngine(config)
    app.state.guardrails = GuardrailPipeline(config)
    app.state.metrics = MetricsCollector()
    logger.info(f"Loaded config for customer: {config.customer.name}")
    yield


def create_app(config_path: str = "config/customer.yaml") -> FastAPI:
    app = FastAPI(
        title="Field AI Deploy",
        description="Customer-deployed AI assistant",
        version="0.1.0",
    )
    app.state.config_path = config_path

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.router.lifespan_context = lifespan

    @app.get("/health", response_model=HealthResponse)
    async def health():
        return HealthResponse(
            status="healthy",
            customer=app.state.config.customer.name,
            version="0.1.0",
        )

    @app.post("/chat", response_model=ChatResponse)
    async def chat(request: ChatRequest, req: Request):
        start = time.time()

        guardrail_result = app.state.guardrails.check_input(
            request.message, user_id=request.user_id
        )

        if not guardrail_result.passed:
            raise HTTPException(status_code=422, detail=guardrail_result.blocked_reason)

        result = app.state.rag.query(
            guardrail_result.sanitized_input,
            conversation_history=request.history,
        )

        answer = app.state.guardrails.check_output(result["answer"])

        latency = time.time() - start
        app.state.metrics.record_query(
            latency=latency,
            input_tokens=result["usage"]["input_tokens"],
            output_tokens=result["usage"]["output_tokens"],
            guardrail_flags=guardrail_result.flags,
        )

        return ChatResponse(
            answer=answer,
            sources=[Source(**s) for s in result["sources"]],
            usage=result["usage"],
            latency=round(latency, 3),
        )

    @app.post("/chat/stream")
    async def chat_stream(request: ChatRequest):
        guardrail_result = app.state.guardrails.check_input(
            request.message, user_id=request.user_id
        )

        if not guardrail_result.passed:
            raise HTTPException(status_code=422, detail=guardrail_result.blocked_reason)

        return StreamingResponse(
            app.state.rag.stream(guardrail_result.sanitized_input, request.history),
            media_type="text/event-stream",
        )

    @app.get("/metrics")
    async def metrics():
        return app.state.metrics.summary()

    return app
