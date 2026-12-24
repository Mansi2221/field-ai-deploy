#!/usr/bin/env bash
set -euo pipefail

# Customer handoff checklist — run before leaving a deployment
echo "=== Field AI Deploy — Customer Handoff Checklist ==="
echo ""

CUSTOMER=${1:-"Customer"}

echo "Deployment for: $CUSTOMER"
echo "Date: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo ""

echo "1. Service Health"
echo "   API:    $(curl -sf http://localhost:8000/health | python3 -c 'import sys,json; print(json.load(sys.stdin)["status"])' 2>/dev/null || echo 'NOT REACHABLE')"
echo "   Qdrant: $(curl -sf http://localhost:6333/healthz | head -c 20 2>/dev/null || echo 'NOT REACHABLE')"
echo "   UI:     $(curl -sf -o /dev/null -w '%{http_code}' http://localhost:3000 2>/dev/null || echo 'NOT REACHABLE')"
echo ""

echo "2. Metrics Snapshot"
curl -sf http://localhost:8000/metrics | python3 -m json.tool 2>/dev/null || echo "   Could not fetch metrics"
echo ""

echo "3. Handoff Checklist"
echo "   [ ] Customer has access to all dashboards"
echo "   [ ] API keys rotated to customer-owned keys"
echo "   [ ] Monitoring alerts configured and tested"
echo "   [ ] Runbook delivered (docs/runbook.md)"
echo "   [ ] Customer team trained on config changes"
echo "   [ ] Backup/restore procedure documented"
echo "   [ ] Escalation contacts exchanged"
echo "   [ ] SLA expectations aligned"
echo ""

echo "4. Config Location"
echo "   Config:  config/customer.yaml"
echo "   Logs:    logs/audit/"
echo "   Data:    data/"
echo ""

echo "=== Handoff report generated ==="
