# Field Deployment Runbook

Step-by-step procedures for common operational tasks.

## Initial Customer Setup

### 1. Pre-deployment checklist
- [ ] Customer config YAML created from appropriate template
- [ ] API keys provisioned and stored in `.env.local`
- [ ] Data sources identified and accessible
- [ ] Network requirements documented (firewall rules, VPN)
- [ ] Customer sign-off on guardrail configuration

### 2. Deploy the stack
```bash
# Validate config first
python scripts/cli.py validate config/customer.yaml

# Run preflight checks
bash scripts/preflight.sh

# Start services
docker compose -f deploy/docker-compose.yaml up -d

# Verify health
bash scripts/health_check.sh
```

### 3. Ingest customer data
```bash
# Dry run to verify sources
python scripts/cli.py ingest config/customer.yaml --dry-run

# Run actual ingestion
python scripts/cli.py ingest config/customer.yaml

# Verify document count in Qdrant
curl localhost:6333/collections/customer_docs | python3 -m json.tool
```

### 4. Smoke test
```bash
curl -X POST http://localhost:8080/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What can you help me with?"}'
```

## Scaling Up

### Add more workers
Edit `deploy/docker-compose.yaml`:
```yaml
services:
  api:
    deploy:
      replicas: 3
```
Then: `docker compose -f deploy/docker-compose.yaml up -d --scale api=3`

### Increase rate limits
In customer config:
```yaml
guardrails:
  cost:
    rate_limit_rpm: 120  # was 60
    daily_limit_usd: 200  # was 100
```
Restart: `docker compose -f deploy/docker-compose.yaml restart api`

## Incident Response

### API returning 500s
1. Check logs: `python scripts/cli.py logs -n 100`
2. Check LLM provider status page
3. Verify API key: `curl -sf http://localhost:8080/health | jq .`
4. If LLM provider is down, the API will queue and retry

### Vector store data corruption
1. Stop ingestion: `docker compose stop api`
2. Restore from latest snapshot: see backup.sh
3. Re-ingest if needed
4. Restart: `docker compose start api`

### Customer reports wrong answers
1. Check the retrieval context in audit logs
2. Verify the source documents are current
3. Adjust chunking parameters if context is too fragmented
4. Consider lowering temperature for more deterministic responses

## Customer Handoff

Run the handoff script after all checks pass:
```bash
bash scripts/handoff.sh
```

This generates the handoff document with:
- Deployment architecture diagram
- Configuration summary
- Monitoring dashboard links
- Escalation contacts
- Maintenance schedule
