"""Run the transparent mock baseline; this is not an LLM benchmark."""

import statistics
import time

from app.investigate import investigate
from app.providers import MockProvider
from app.scenarios import all_scenarios


def main():
    cases = all_scenarios()
    latencies_ms = []
    correct = 0
    for incident, expected in cases:
        start = time.perf_counter()
        diagnosis = investigate(incident, MockProvider()).diagnosis
        latencies_ms.append((time.perf_counter() - start) * 1000)
        correct += diagnosis.state.value == expected["state"] and diagnosis.cause == expected["cause"]
    ordered = sorted(latencies_ms)
    p95 = ordered[int(0.95 * (len(ordered) - 1))]
    print(f"mock labels: {correct}/{len(cases)}")
    print(f"local p50: {statistics.median(ordered):.3f} ms; p95: {p95:.3f} ms (n={len(cases)})")
    print("Live model calls: 0; spend: INR 0; these timings exclude network and model latency")


if __name__ == "__main__":
    main()
