#!/usr/bin/env bash
set -euo pipefail

# Pre-deployment checks for customer environment
echo "=== Field AI Deploy — Preflight Checks ==="
echo ""

PASS=0
FAIL=0

check() {
    local name="$1"
    local cmd="$2"
    if eval "$cmd" > /dev/null 2>&1; then
        echo "  ✓ $name"
        ((PASS++))
    else
        echo "  ✗ $name"
        ((FAIL++))
    fi
}

echo "Infrastructure:"
check "Docker running" "docker info"
check "Docker Compose available" "docker compose version"
check "Port 8000 available" "! lsof -i :8000"
check "Port 3000 available" "! lsof -i :3000"
check "Port 6333 available" "! lsof -i :6333"

echo ""
echo "Configuration:"
check "Customer config exists" "test -f config/customer.yaml"
check "Config valid YAML" "python -c 'import yaml; yaml.safe_load(open(\"config/customer.yaml\"))'"
check ".env file exists" "test -f .env"

echo ""
echo "API Keys:"
check "ANTHROPIC_API_KEY set" "test -n \"\${ANTHROPIC_API_KEY:-}\""
check "OPENAI_API_KEY set" "test -n \"\${OPENAI_API_KEY:-}\""

echo ""
echo "Data:"
check "Data directory exists" "test -d data/"
check "Data directory not empty" "test -n \"\$(ls -A data/ 2>/dev/null)\""

echo ""
echo "=== Results: $PASS passed, $FAIL failed ==="

if [ "$FAIL" -gt 0 ]; then
    echo ""
    echo "Fix the failing checks before deploying."
    exit 1
fi

echo ""
echo "All checks passed. Ready to deploy."
