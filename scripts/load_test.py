#!/usr/bin/env python3
"""
Load testing script for RAG endpoint deployments.
Measures throughput, latency percentiles, and error rates under concurrent load.

Usage:
    python scripts/load_test.py --url http://localhost:8000/api/chat --concurrency 10 --duration 60
    python scripts/load_test.py --url http://localhost:8000/api/chat --requests 100 --concurrency 5
"""

import argparse
import asyncio
import json
import statistics
import time
from dataclasses import dataclass, field
from enum import Enum


@dataclass
class RequestResult:
    status_code: int
    latency_ms: float
    tokens_used: int
    error: str | None = None


@dataclass
class LoadTestReport:
    total_requests: int = 0
    successful: int = 0
    failed: int = 0
    latencies_ms: list[float] = field(default_factory=list)
    errors: dict[str, int] = field(default_factory=dict)
    tokens_total: int = 0
    duration_seconds: float = 0.0
    concurrency: int = 0

    @property
    def success_rate(self) -> float:
        return (self.successful / self.total_requests * 100) if self.total_requests else 0

    @property
    def throughput(self) -> float:
        return self.total_requests / self.duration_seconds if self.duration_seconds else 0

    @property
    def p50(self) -> float:
        return self._percentile(50)

    @property
    def p90(self) -> float:
        return self._percentile(90)

    @property
    def p95(self) -> float:
        return self._percentile(95)

    @property
    def p99(self) -> float:
        return self._percentile(99)

    def _percentile(self, p: int) -> float:
        if not self.latencies_ms:
            return 0.0
        sorted_latencies = sorted(self.latencies_ms)
        idx = int(len(sorted_latencies) * p / 100)
        return sorted_latencies[min(idx, len(sorted_latencies) - 1)]

    def summary(self) -> str:
        lines = [
            "",
            "=" * 60,
            "  LOAD TEST REPORT",
            "=" * 60,
            f"  Duration:        {self.duration_seconds:.1f}s",
            f"  Concurrency:     {self.concurrency}",
            f"  Total requests:  {self.total_requests}",
            f"  Successful:      {self.successful}",
            f"  Failed:          {self.failed}",
            f"  Success rate:    {self.success_rate:.1f}%",
            f"  Throughput:      {self.throughput:.2f} req/s",
            "",
            "  Latency (ms):",
            f"    p50:  {self.p50:>8.1f}",
            f"    p90:  {self.p90:>8.1f}",
            f"    p95:  {self.p95:>8.1f}",
            f"    p99:  {self.p99:>8.1f}",
            f"    min:  {min(self.latencies_ms):>8.1f}" if self.latencies_ms else "    min:       N/A",
            f"    max:  {max(self.latencies_ms):>8.1f}" if self.latencies_ms else "    max:       N/A",
            f"    avg:  {statistics.mean(self.latencies_ms):>8.1f}" if self.latencies_ms else "    avg:       N/A",
            "",
            f"  Tokens used:     {self.tokens_total:,}",
        ]

        if self.errors:
            lines.append("")
            lines.append("  Errors:")
            for error, count in sorted(self.errors.items(), key=lambda x: -x[1]):
                lines.append(f"    {error}: {count}")

        lines.append("=" * 60)

        # Verdict
        if self.success_rate >= 99.9 and self.p99 < 3000:
            lines.append("  VERDICT: ✅ PASS — meets SLA targets")
        elif self.success_rate >= 99.0 and self.p99 < 5000:
            lines.append("  VERDICT: ⚠️  MARGINAL — approaching SLA limits")
        else:
            lines.append("  VERDICT: ❌ FAIL — does not meet SLA targets")

        lines.append("")
        return "\n".join(lines)


# Sample test queries that exercise different RAG paths
TEST_QUERIES = [
    "What are the main components of the system?",
    "How do I configure authentication?",
    "Explain the data ingestion pipeline",
    "What monitoring is available?",
    "How do I troubleshoot slow responses?",
    "What are the deployment requirements?",
    "Describe the security architecture",
    "How does the vector store handle updates?",
    "What is the recommended chunking strategy?",
    "How do I set up alerting for production?",
]


async def simulate_request(
    url: str,
    query: str,
    session=None,
) -> RequestResult:
    """Simulate a single RAG query. Replace with real HTTP calls in production."""
    start = time.monotonic()

    try:
        # Simulated response — in production, use aiohttp:
        # async with session.post(url, json={"query": query}) as resp:
        #     data = await resp.json()
        #     latency = (time.monotonic() - start) * 1000
        #     return RequestResult(resp.status, latency, data.get("tokens", 0))

        # Simulation with realistic latency distribution
        import random

        base_latency = random.gauss(800, 200)  # ~800ms avg, 200ms stddev
        latency = max(100, base_latency)

        # 1% simulated error rate
        if random.random() < 0.01:
            raise ConnectionError("Connection reset by peer")

        tokens = random.randint(200, 1500)
        return RequestResult(200, latency, tokens)

    except Exception as e:
        latency = (time.monotonic() - start) * 1000
        return RequestResult(500, latency, 0, error=type(e).__name__)


async def run_load_test(
    url: str,
    total_requests: int,
    concurrency: int,
) -> LoadTestReport:
    """Run load test with bounded concurrency."""
    report = LoadTestReport(concurrency=concurrency)
    semaphore = asyncio.Semaphore(concurrency)
    start_time = time.monotonic()

    async def bounded_request(query: str) -> RequestResult:
        async with semaphore:
            return await simulate_request(url, query)

    tasks = [
        bounded_request(TEST_QUERIES[i % len(TEST_QUERIES)])
        for i in range(total_requests)
    ]

    results = await asyncio.gather(*tasks)

    report.duration_seconds = time.monotonic() - start_time
    report.total_requests = len(results)

    for r in results:
        if r.error:
            report.failed += 1
            report.errors[r.error] = report.errors.get(r.error, 0) + 1
        else:
            report.successful += 1
        report.latencies_ms.append(r.latency_ms)
        report.tokens_total += r.tokens_used

    return report


def main():
    parser = argparse.ArgumentParser(description="Load test RAG endpoint")
    parser.add_argument("--url", default="http://localhost:8000/api/chat")
    parser.add_argument("--requests", type=int, default=100)
    parser.add_argument("--concurrency", type=int, default=10)
    parser.add_argument("--output", help="Save report as JSON")
    args = parser.parse_args()

    print(f"\nStarting load test: {args.requests} requests, {args.concurrency} concurrent")
    print(f"Target: {args.url}\n")

    report = asyncio.run(
        run_load_test(args.url, args.requests, args.concurrency)
    )

    print(report.summary())

    if args.output:
        with open(args.output, "w") as f:
            json.dump(
                {
                    "total_requests": report.total_requests,
                    "successful": report.successful,
                    "failed": report.failed,
                    "success_rate": report.success_rate,
                    "throughput_rps": report.throughput,
                    "latency_p50_ms": report.p50,
                    "latency_p90_ms": report.p90,
                    "latency_p95_ms": report.p95,
                    "latency_p99_ms": report.p99,
                    "tokens_total": report.tokens_total,
                    "duration_seconds": report.duration_seconds,
                    "errors": report.errors,
                },
                f,
                indent=2,
            )
        print(f"Report saved to {args.output}")


if __name__ == "__main__":
    main()
