#!/bin/bash
# Health check script for field deployments
# Validates all services are running and responsive

set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

API_HOST="${API_HOST:-localhost}"
API_PORT="${API_PORT:-8080}"
QDRANT_HOST="${QDRANT_HOST:-localhost}"
QDRANT_PORT="${QDRANT_PORT:-6333}"

pass=0
fail=0
warn=0

check() {
    local name="$1"
    local cmd="$2"
    if eval "$cmd" > /dev/null 2>&1; then
        echo -e "  ${GREEN}✓${NC} $name"
        ((pass++))
    else
        echo -e "  ${RED}✗${NC} $name"
        ((fail++))
    fi
}

warn_check() {
    local name="$1"
    local cmd="$2"
    if eval "$cmd" > /dev/null 2>&1; then
        echo -e "  ${GREEN}✓${NC} $name"
        ((pass++))
    else
        echo -e "  ${YELLOW}⚠${NC} $name"
        ((warn++))
    fi
}

echo "=== Field AI Deploy Health Check ==="
echo ""

echo "Services:"
check "API server responding" "curl -sf http://${API_HOST}:${API_PORT}/health"
check "Qdrant vector store" "curl -sf http://${QDRANT_HOST}:${QDRANT_PORT}/healthz"
warn_check "Metrics endpoint" "curl -sf http://${API_HOST}:${API_PORT}/metrics"

echo ""
echo "Configuration:"
check "Config file exists" "test -f config/*.yaml"
check "Environment variables loaded" "test -n '${LLM_API_KEY:-}'"
warn_check ".env.local exists" "test -f .env.local"

echo ""
echo "Docker:"
check "Docker daemon running" "docker info"
check "All containers up" "docker compose -f deploy/docker-compose.yaml ps --status running | grep -q api"
warn_check "No restart loops" "[ $(docker inspect --format='{{.RestartCount}}' field-ai-deploy-api-1 2>/dev/null || echo 0) -lt 3 ]"

echo ""
echo "Storage:"
check "Data directory accessible" "test -d /data || test -d data"
warn_check "Log directory writable" "test -w /var/log/field-deploy 2>/dev/null || test -w logs"
warn_check "Disk usage under 80%" "[ $(df / | tail -1 | awk '{print $5}' | tr -d '%') -lt 80 ]"

echo ""
echo "=== Results ==="
echo -e "  ${GREEN}Passed: ${pass}${NC}"
[ $warn -gt 0 ] && echo -e "  ${YELLOW}Warnings: ${warn}${NC}"
[ $fail -gt 0 ] && echo -e "  ${RED}Failed: ${fail}${NC}"

if [ $fail -gt 0 ]; then
    echo -e "\n${RED}UNHEALTHY${NC} — $fail check(s) failed"
    exit 1
elif [ $warn -gt 0 ]; then
    echo -e "\n${YELLOW}DEGRADED${NC} — $warn warning(s)"
    exit 0
else
    echo -e "\n${GREEN}HEALTHY${NC}"
    exit 0
fi
