from __future__ import annotations

import time
from collections import defaultdict
from dataclasses import dataclass, field


@dataclass
class QueryRecord:
    timestamp: float
    latency: float
    input_tokens: int
    output_tokens: int
    guardrail_flags: list[str]


class MetricsCollector:
    """Collect and expose operational metrics for the deployment."""

    def __init__(self):
        self._queries: list[QueryRecord] = []
        self._guardrail_hits: dict[str, int] = defaultdict(int)
        self._start_time = time.time()

    def record_query(
        self,
        latency: float,
        input_tokens: int,
        output_tokens: int,
        guardrail_flags: list[str] | None = None,
    ):
        record = QueryRecord(
            timestamp=time.time(),
            latency=latency,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            guardrail_flags=guardrail_flags or [],
        )
        self._queries.append(record)

        for flag in record.guardrail_flags:
            self._guardrail_hits[flag] += 1

    def summary(self) -> dict:
        """Return a summary of collected metrics."""
        now = time.time()
        uptime = now - self._start_time

        if not self._queries:
            return {
                "uptime_seconds": round(uptime),
                "total_queries": 0,
                "queries_last_hour": 0,
            }

        hour_ago = now - 3600
        recent = [q for q in self._queries if q.timestamp > hour_ago]
        latencies = [q.latency for q in self._queries]

        total_input = sum(q.input_tokens for q in self._queries)
        total_output = sum(q.output_tokens for q in self._queries)

        return {
            "uptime_seconds": round(uptime),
            "total_queries": len(self._queries),
            "queries_last_hour": len(recent),
            "latency": {
                "p50": round(sorted(latencies)[len(latencies) // 2], 3),
                "p95": round(sorted(latencies)[int(len(latencies) * 0.95)], 3),
                "avg": round(sum(latencies) / len(latencies), 3),
            },
            "tokens": {
                "total_input": total_input,
                "total_output": total_output,
            },
            "guardrail_hits": dict(self._guardrail_hits),
        }
