#!/bin/bash
# Log rotation for field deployments
# Run daily via cron: 0 2 * * * /path/to/rotate_logs.sh

set -euo pipefail

LOG_DIR="${LOG_DIR:-/var/log/field-deploy}"
RETENTION_DAYS="${RETENTION_DAYS:-30}"
MAX_SIZE_MB="${MAX_SIZE_MB:-100}"

echo "[$(date -Iseconds)] Starting log rotation"

# Rotate audit logs
if [ -f "$LOG_DIR/audit.jsonl" ]; then
    size=$(du -m "$LOG_DIR/audit.jsonl" | cut -f1)
    if [ "$size" -gt "$MAX_SIZE_MB" ]; then
        timestamp=$(date +%Y%m%d_%H%M%S)
        mv "$LOG_DIR/audit.jsonl" "$LOG_DIR/audit_${timestamp}.jsonl"
        gzip "$LOG_DIR/audit_${timestamp}.jsonl"
        echo "  Rotated audit.jsonl (${size}MB) -> audit_${timestamp}.jsonl.gz"
    fi
fi

# Rotate application logs
for logfile in "$LOG_DIR"/*.log; do
    [ -f "$logfile" ] || continue
    size=$(du -m "$logfile" | cut -f1)
    if [ "$size" -gt "$MAX_SIZE_MB" ]; then
        timestamp=$(date +%Y%m%d_%H%M%S)
        base=$(basename "$logfile" .log)
        mv "$logfile" "$LOG_DIR/${base}_${timestamp}.log"
        gzip "$LOG_DIR/${base}_${timestamp}.log"
        echo "  Rotated ${base}.log (${size}MB)"
    fi
done

# Clean old compressed logs
deleted=$(find "$LOG_DIR" -name "*.gz" -mtime +"$RETENTION_DAYS" -delete -print | wc -l)
if [ "$deleted" -gt 0 ]; then
    echo "  Deleted $deleted log files older than ${RETENTION_DAYS} days"
fi

echo "[$(date -Iseconds)] Log rotation complete"
