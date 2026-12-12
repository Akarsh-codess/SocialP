"""Staged local concurrency load test script for SocialP API."""

from __future__ import annotations

import argparse
import statistics
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed


def _hit(url: str, timeout: float = 5.0) -> tuple[int, float]:
    start = time.perf_counter()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "SocialP-LoadTest/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            resp.read()
            return resp.status, (time.perf_counter() - start) * 1000.0
    except urllib.error.HTTPError as exc:
        return exc.code, (time.perf_counter() - start) * 1000.0
    except Exception:
        return 0, (time.perf_counter() - start) * 1000.0


def run_stage(base_url: str, endpoint: str, concurrency: int, total_requests: int) -> dict:
    url = base_url.rstrip("/") + endpoint
    latencies: list[float] = []
    status_counts: dict[int, int] = {}
    t0 = time.perf_counter()

    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        futures = [pool.submit(_hit, url) for _ in range(total_requests)]
        for fut in as_completed(futures):
            code, ms = fut.result()
            latencies.append(ms)
            status_counts[code] = status_counts.get(code, 0) + 1

    elapsed = max(0.001, time.perf_counter() - t0)
    latencies.sort()
    p95 = latencies[min(len(latencies) - 1, int(0.95 * len(latencies)))] if latencies else 0.0
    return {
        "endpoint": endpoint,
        "concurrency": concurrency,
        "requests": total_requests,
        "rps": round(total_requests / elapsed, 2),
        "p50_ms": round(statistics.median(latencies), 2) if latencies else 0.0,
        "p95_ms": round(p95, 2),
        "statuses": status_counts,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="SocialP API staged load test")
    parser.add_argument("--base-url", default="http://127.0.0.1:5000")
    parser.add_argument("--stages", default="5,20,50")
    parser.add_argument("--requests-per-stage", type=int, default=60)
    args = parser.parse_args()

    for conc in [int(x.strip()) for x in args.stages.split(",") if x.strip()]:
        for ep in ("/api/v1/health", "/api/v1/public/stats"):
            result = run_stage(args.base_url, ep, conc, args.requests_per_stage)
            print(result)


if __name__ == "__main__":
    main()
