# field-ai-deploy

**Drop-in AI deployment toolkit for customer environments.**

Built for the FDE workflow: show up at a customer site, ingest their data, stand up a working AI system, hand it over running.

## What It Does

1. **Ingest** — Point it at a customer's data (PDFs, CSVs, APIs, databases) → automatic chunking, embedding, vector store
2. **Configure** — Single YAML config per customer: model, guardrails, auth, branding, data sources
3. **Serve** — FastAPI backend with RAG chat, structured extraction, and streaming responses
4. **Monitor** — Built-in cost tracking, latency histograms, guardrail hit rates, per-query audit log
5. **Deploy** — Docker Compose for on-prem, one-click Vercel/Railway for cloud, Terraform for AWS

## Why This Exists

Every FDE engagement starts the same way: "Can you plug AI into our existing workflow?" This toolkit is the answer — a battle-tested starting point that gets a working demo in front of the customer in hours, not weeks.

## Architecture

```
┌─────────────────────────────────────────────────────┐
│  Customer Environment                                │
│                                                      │
│  ┌──────────┐    ┌──────────────┐    ┌────────────┐ │
│  │  Ingester │───▶│  Vector Store │◀───│  FastAPI    │ │
│  │  (docs,   │    │  (Qdrant /   │    │  Backend   │ │
│  │   APIs,   │    │   FAISS /    │    │  + RAG     │ │
│  │   DBs)    │    │   Chroma)    │    │  + Guards  │ │
│  └──────────┘    └──────────────┘    └─────┬──────┘ │
│                                            │        │
│  ┌──────────────────────────────────────────┘        │
│  │                                                   │
│  │  ┌────────────┐    ┌────────────┐                │
│  └─▶│  Next.js    │    │  Monitor   │                │
│     │  Chat UI    │    │  Dashboard │                │
│     │  (branded)  │    │  (ops)     │                │
│     └────────────┘    └────────────┘                │
└─────────────────────────────────────────────────────┘
```

## Quick Start

```bash
# 1. Clone and configure
cp config/example.yaml config/customer.yaml
# Edit customer.yaml with their specifics

# 2. Ingest customer data
python -m field_deploy.ingest --config config/customer.yaml

# 3. Start the stack
docker compose up

# 4. Open the UI
open http://localhost:3000
```

## Customer Config (single YAML)

```yaml
customer:
  name: "Acme Corp"
  branding:
    primary_color: "#1a365d"
    logo_url: "/assets/acme-logo.png"

data_sources:
  - type: pdf_directory
    path: /data/customer-docs/
  - type: postgres
    connection: ${DATABASE_URL}
    query: "SELECT id, content, metadata FROM knowledge_base"
  - type: api
    url: "https://api.acme.com/articles"
    auth: bearer ${ACME_API_KEY}

ai:
  model: claude-sonnet-4-20250514
  embedding_model: text-embedding-3-small
  vector_store: qdrant
  temperature: 0.1
  max_tokens: 2048

guardrails:
  pii_redaction: true
  topic_boundaries: ["company products", "internal policies", "customer support"]
  blocked_topics: ["competitor pricing", "legal advice"]
  max_cost_per_query: 0.05

auth:
  provider: okta
  client_id: ${OKTA_CLIENT_ID}
  allowed_domains: ["acme.com"]

monitoring:
  log_queries: true
  cost_alerts:
    daily_limit: 50.00
    alert_email: ops@acme.com
```

## Project Structure

```
field-ai-deploy/
├── config/
│   ├── example.yaml          # Template config
│   └── schemas/              # JSON Schema for validation
├── field_deploy/
│   ├── ingest/               # Data ingestion pipeline
│   │   ├── pdf.py
│   │   ├── csv.py
│   │   ├── database.py
│   │   └── api.py
│   ├── rag/                  # RAG engine
│   │   ├── retriever.py
│   │   ├── reranker.py
│   │   └── generator.py
│   ├── guardrails/           # Safety layer
│   │   ├── pii.py
│   │   ├── topic_filter.py
│   │   └── cost_guard.py
│   ├── api/                  # FastAPI application
│   │   ├── main.py
│   │   ├── routes/
│   │   └── middleware/
│   └── monitor/              # Observability
│       ├── metrics.py
│       ├── audit.py
│       └── alerts.py
├── ui/                       # Next.js chat interface
├── deploy/
│   ├── docker-compose.yaml
│   ├── terraform/
│   └── railway.toml
├── tests/
└── scripts/
    ├── preflight.sh          # Pre-deployment checks
    └── handoff.sh            # Customer handoff checklist
```

## FDE Workflow

This toolkit maps to the standard FDE engagement:

| Phase | What Happens | Toolkit Support |
|-------|-------------|-----------------|
| **Discovery** | Understand customer's data, users, constraints | `config/schemas/` validates requirements |
| **Data Onboarding** | Ingest their docs, DBs, APIs | `field_deploy/ingest/` handles all source types |
| **PoC Build** | Stand up working demo in hours | `docker compose up` with their config |
| **Guardrails** | Enforce their compliance/security needs | `field_deploy/guardrails/` — PII, topics, cost |
| **Handoff** | Give them a system they can run | `scripts/handoff.sh` — health checks, runbook |
| **Monitor** | Watch it in production, iterate | `field_deploy/monitor/` — alerts, audit, cost |

## Tech Stack

- **Backend:** Python, FastAPI, LangChain, Anthropic SDK
- **Vector Store:** Qdrant (default), FAISS, Chroma (swappable)
- **Embeddings:** OpenAI text-embedding-3-small (default), configurable
- **LLM:** Claude (default), OpenAI, any LiteLLM-compatible model
- **Frontend:** Next.js 15, Tailwind CSS, Vercel AI SDK
- **Infra:** Docker Compose, Terraform (AWS), Railway/Vercel

## License

MIT
