from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class AuditLogger:
    """Append-only audit log for all queries and responses."""

    def __init__(self, log_dir: str = "logs/audit", retention_days: int = 90):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.retention_days = retention_days

    def log_query(
        self,
        query: str,
        response: str,
        user_id: str | None,
        sources: list[dict[str, Any]],
        usage: dict[str, int],
        guardrail_flags: list[str],
        latency: float,
    ):
        """Log a complete query-response cycle."""
        entry = {
            "timestamp": time.time(),
            "iso_time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "user_id": user_id,
            "query": query,
            "response_length": len(response),
            "source_count": len(sources),
            "usage": usage,
            "guardrail_flags": guardrail_flags,
            "latency_seconds": round(latency, 3),
        }

        log_file = self.log_dir / f"audit_{time.strftime('%Y-%m-%d')}.jsonl"
        with open(log_file, "a") as f:
            f.write(json.dumps(entry) + "\n")

    def cleanup_old_logs(self):
        """Remove audit logs older than retention period."""
        cutoff = time.time() - (self.retention_days * 86400)
        for log_file in self.log_dir.glob("audit_*.jsonl"):
            if log_file.stat().st_mtime < cutoff:
                log_file.unlink()
                logger.info(f"Removed old audit log: {log_file.name}")
