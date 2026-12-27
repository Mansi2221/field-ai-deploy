# Troubleshooting Guide

Common issues encountered during field deployments and their resolutions.

## Connection Issues

### Qdrant vector store unreachable
**Symptom**: `ConnectionRefusedError` when starting the RAG engine.
**Cause**: Qdrant container not running or network misconfiguration.
**Fix**:
```bash
docker compose -f deploy/docker-compose.yaml ps qdrant
docker compose -f deploy/docker-compose.yaml restart qdrant
# Verify connectivity
curl http://localhost:6333/healthz
```

### API key rejected by LLM provider
**Symptom**: `401 Unauthorized` on first chat request.
**Cause**: API key not set or expired.
**Fix**:
```bash
# Check if the key is loaded
python -c "from field_deploy.config import load_config; c = load_config('config/example.yaml'); print(c.llm.api_key[:8] + '...')"
# Rotate the key in .env and restart
echo "LLM_API_KEY=sk-new-key-here" >> .env
docker compose -f deploy/docker-compose.yaml restart api
```

## Data Ingestion

### PDF loader returns empty documents
**Symptom**: Ingestion completes but vector store has 0 documents.
**Cause**: Scanned PDFs without OCR text layer.
**Fix**: Pre-process with OCR before ingestion:
```bash
pip install pytesseract
python scripts/ocr_preprocess.py --input data/scanned/ --output data/processed/
```

### CSV ingestion fails on encoding
**Symptom**: `UnicodeDecodeError` during CSV loading.
**Fix**: Specify encoding in customer config:
```yaml
sources:
  - type: csv
    path: data/customers.csv
    encoding: utf-8-sig  # handles BOM
```

## Performance

### High latency on first request
**Symptom**: First query takes 10-30 seconds, subsequent queries are fast.
**Cause**: Model cold start and embedding cache population.
**Fix**: Add a warmup request to the healthcheck:
```yaml
# In customer config
api:
  warmup: true
  warmup_query: "Hello"
```

### Memory usage grows over time
**Symptom**: Container OOM-killed after hours of operation.
**Cause**: Audit log kept in memory without rotation.
**Fix**:
```yaml
monitor:
  audit:
    max_entries: 10000
    rotation: daily
```

## Guardrails

### PII redaction false positives
**Symptom**: Normal business terms flagged as PII.
**Cause**: Regex patterns too broad for customer's domain.
**Fix**: Add domain-specific allowlist:
```yaml
guardrails:
  pii:
    allowlist:
      - "ACME Corp"
      - "Project Phoenix"
```

### Topic filter blocks valid queries
**Symptom**: Users can't ask about legitimate business topics.
**Fix**: Expand the allowed topics in customer config:
```yaml
guardrails:
  topics:
    allowed:
      - "product support"
      - "billing"
      - "technical documentation"
      - "inventory management"  # add customer-specific topics
```
