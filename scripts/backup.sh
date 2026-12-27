#!/bin/bash
# Backup script for field deployment data
# Creates timestamped snapshots of config, data, and vector store

set -euo pipefail

BACKUP_DIR="${BACKUP_DIR:-/backups/field-deploy}"
QDRANT_HOST="${QDRANT_HOST:-localhost}"
QDRANT_PORT="${QDRANT_PORT:-6333}"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_PATH="${BACKUP_DIR}/${TIMESTAMP}"

echo "[$(date -Iseconds)] Starting backup to ${BACKUP_PATH}"

mkdir -p "$BACKUP_PATH"/{config,data,snapshots}

# Backup configuration
echo "  Backing up configuration..."
cp -r config/ "$BACKUP_PATH/config/"
[ -f .env.local ] && cp .env.local "$BACKUP_PATH/config/.env.local"

# Backup ingested data manifest
echo "  Backing up data manifest..."
if [ -d data ]; then
    find data -type f -exec md5sum {} \; > "$BACKUP_PATH/data/manifest.md5"
    echo "  $(wc -l < "$BACKUP_PATH/data/manifest.md5") files recorded"
fi

# Snapshot Qdrant collections
echo "  Creating Qdrant snapshot..."
collections=$(curl -sf "http://${QDRANT_HOST}:${QDRANT_PORT}/collections" | python3 -c "
import sys, json
data = json.load(sys.stdin)
for c in data.get('result', {}).get('collections', []):
    print(c['name'])
" 2>/dev/null || echo "")

for collection in $collections; do
    echo "    Snapshotting collection: ${collection}"
    curl -sf -X POST "http://${QDRANT_HOST}:${QDRANT_PORT}/collections/${collection}/snapshots" \
        -o "$BACKUP_PATH/snapshots/${collection}.snapshot" || \
        echo "    Warning: failed to snapshot ${collection}"
done

# Backup audit logs
echo "  Backing up audit logs..."
if [ -d /var/log/field-deploy ]; then
    cp /var/log/field-deploy/audit.jsonl "$BACKUP_PATH/audit.jsonl" 2>/dev/null || true
fi

# Create archive
echo "  Creating archive..."
tar -czf "${BACKUP_DIR}/${TIMESTAMP}.tar.gz" -C "$BACKUP_DIR" "$TIMESTAMP"
rm -rf "$BACKUP_PATH"

size=$(du -h "${BACKUP_DIR}/${TIMESTAMP}.tar.gz" | cut -f1)
echo "[$(date -Iseconds)] Backup complete: ${TIMESTAMP}.tar.gz (${size})"
