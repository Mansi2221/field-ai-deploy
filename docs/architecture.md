# Architecture Overview

## System Components

```
┌─────────────────────────────────────────────────────┐
│                   Customer App                       │
│              (Web / Mobile / Slack)                   │
└──────────────────────┬──────────────────────────────┘
                       │ HTTPS
                       ▼
┌─────────────────────────────────────────────────────┐
│                  API Gateway                         │
│            (FastAPI + Uvicorn)                        │
│  ┌──────────┐  ┌──────────┐  ┌──────────────────┐   │
│  │ /chat    │  │ /stream  │  │ /health /metrics │   │
│  └────┬─────┘  └────┬─────┘  └──────────────────┘   │
└───────┼──────────────┼──────────────────────────────┘
        │              │
        ▼              ▼
┌─────────────────────────────────────────────────────┐
│              Guardrails Pipeline                     │
│  ┌─────────┐  ┌──────────┐  ┌───────────────────┐   │
│  │ PII     │  │ Topic    │  │ Cost / Rate       │   │
│  │ Filter  │  │ Filter   │  │ Limiter           │   │
│  └─────────┘  └──────────┘  └───────────────────┘   │
└──────────────────────┬──────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────┐
│                 RAG Engine                           │
│  ┌──────────────┐    ┌──────────────────────────┐   │
│  │ Retriever    │    │ LLM (Anthropic/OpenAI)   │   │
│  │ (Qdrant +   │───▶│ with retrieved context    │   │
│  │  reranking)  │    │                          │   │
│  └──────┬───────┘    └──────────────────────────┘   │
└─────────┼───────────────────────────────────────────┘
          │
          ▼
┌─────────────────────┐  ┌────────────────────────────┐
│   Qdrant Vector     │  │   Data Ingestion Pipeline  │
│   Store             │  │  ┌─────┐ ┌─────┐ ┌──────┐ │
│   (Collections per  │◀─│  │ PDF │ │ CSV │ │ API  │ │
│    customer)        │  │  └─────┘ └─────┘ └──────┘ │
└─────────────────────┘  └────────────────────────────┘

┌─────────────────────────────────────────────────────┐
│                  Monitoring                          │
│  ┌────────────┐  ┌────────────┐  ┌──────────────┐   │
│  │ Prometheus │  │ Audit Log  │  │ Cost Tracker │   │
│  │ Metrics    │  │ (JSONL)    │  │              │   │
│  └────────────┘  └────────────┘  └──────────────┘   │
└─────────────────────────────────────────────────────┘
```

## Data Flow

1. **Request** arrives at the API gateway
2. **Guardrails** pipeline processes input: PII redaction → topic filtering → rate limiting
3. **Retriever** searches Qdrant for relevant document chunks
4. **Reranker** scores and filters the top-k results
5. **LLM** generates a response using retrieved context
6. **Guardrails** pipeline processes output: PII check on response
7. **Response** returned to customer app
8. **Audit** logger records the interaction (configurable detail level)
9. **Metrics** collector tracks latency, tokens, and costs

## Deployment Topology

### Single-node (default)
All services on one machine via Docker Compose. Suitable for <100 RPM.

### Multi-node
- API + guardrails on compute nodes (scale horizontally)
- Qdrant on dedicated storage node (persistent volume)
- Shared monitoring via Prometheus federation

## Configuration

Each customer gets a YAML config file that controls:
- LLM provider and model selection
- Data sources and ingestion schedule
- Guardrail strictness and allowed topics
- Cost limits and rate limiting
- Monitoring and audit settings

See `config/` for templates by industry.
