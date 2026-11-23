"""Bounded Week 1 live evaluation over synthetic development cases."""

import argparse
import json
import os
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path

from app.investigate import investigate, partial_report
from app.providers import GeminiProvider
from app.scenarios import all_scenarios


MODEL_ID = "gemini-3.1-flash-lite"
EVAL_DIR = Path(__file__).resolve().parent.parent / "evals"
PAID_INPUT_USD_PER_MILLION = 0.25
PAID_OUTPUT_USD_PER_MILLION = 1.50


class CapturingProvider:
    def __init__(self):
        self.provider = GeminiProvider(model_id=MODEL_ID)
        self.result = None

    def generate(self, incident):
        self.result = self.provider.generate(incident)
        return self.result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--max-cases", type=int, default=20)
    parser.add_argument("--case-id", help="Run one named synthetic case")
    parser.add_argument("--spacing-seconds", type=float, default=4.0)
    parser.add_argument("--max-wall-seconds", type=float, default=240.0)
    parser.add_argument("--max-recorded-usd", type=float, default=0.05)
    args = parser.parse_args()
    if (not args.live or not 1 <= args.max_cases <= 20 or args.spacing_seconds < 0
            or args.max_wall_seconds <= 0 or args.max_recorded_usd <= 0):
        parser.error("use --live and positive limits for 1-20 cases")

    os.environ["SENTINEL_ALLOW_LIVE"] = "1"
    cases = all_scenarios()
    if args.case_id:
        cases = [item for item in cases if item[0].id == args.case_id]
        if not cases:
            parser.error("unknown case ID")
    cases = cases[:args.max_cases]
    EVAL_DIR.mkdir(exist_ok=True)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = EVAL_DIR / f"week1-{MODEL_ID}-{run_id}.jsonl"
    rows = []
    run_started = time.monotonic()
    stop_reason = None
    recorded_cost = 0.0

    with path.open("w", encoding="utf-8") as output:
        for index, (incident, expected) in enumerate(cases):
            if time.monotonic() - run_started >= args.max_wall_seconds:
                stop_reason = "time_limit"
                break
            if index:
                time.sleep(args.spacing_seconds)
            if time.monotonic() - run_started >= args.max_wall_seconds:
                stop_reason = "time_limit"
                break
            provider = CapturingProvider()
            row = {"incident_id": incident.id, "model": MODEL_ID, "expected": expected}
            started = time.perf_counter()
            try:
                report = investigate(incident, provider)
                row.update({
                    "status": "valid_report",
                    "state": report.diagnosis.state.value,
                    "cause": report.diagnosis.cause,
                    "confirmed": report.diagnosis.confirmed,
                    "next_step": report.diagnosis.next_step,
                    "evidence_ids": report.evidence_ids,
                    "correct_label": report.diagnosis.state.value == expected["state"]
                                     and report.diagnosis.cause == expected["cause"],
                })
            except Exception as error:
                row.update({
                    "status": "error",
                    "error_type": type(error).__name__,
                    "http_status": getattr(error, "status", None),
                    "partial_report": partial_report(incident, error).model_dump(mode="json"),
                })
                if provider.result is not None:
                    row["stage"] = "report_validation"
                    row["diagnosis"] = provider.result.diagnosis.model_dump(mode="json")
                    row["validation_reason"] = str(error)
                else:
                    row["stage"] = "generation"
            row["latency_seconds"] = round(time.perf_counter() - started, 3)
            if provider.result is not None:
                row.update({
                    "resolved_model_id": provider.result.resolved_model_id,
                    "input_tokens": provider.result.input_tokens,
                    "output_tokens": provider.result.output_tokens,
                    "thought_tokens": provider.result.thought_tokens,
                    "total_tokens": provider.result.total_tokens,
                })
            rows.append(row)
            output.write(json.dumps(row) + "\n")
            output.flush()
            print(f"{incident.id}: {row['status']} {row.get('state', row.get('http_status', ''))}", flush=True)
            if row.get("http_status") == "RESOURCE_EXHAUSTED":
                stop_reason = "project_quota"
                break
            if sum(item["status"] == "error" for item in rows) >= 3:
                stop_reason = "three_errors"
                break
            recorded_cost = sum(
                ((item.get("input_tokens") or 0) * PAID_INPUT_USD_PER_MILLION
                 + ((item.get("output_tokens") or 0) + (item.get("thought_tokens") or 0))
                 * PAID_OUTPUT_USD_PER_MILLION) / 1_000_000
                for item in rows
            )
            if recorded_cost >= args.max_recorded_usd:
                stop_reason = "recorded_cost_limit"
                break

    latencies = sorted(row["latency_seconds"] for row in rows)
    good = [row for row in rows if row["status"] == "valid_report"]
    summary = {
        "model": MODEL_ID,
        "attempted": len(rows),
        "planned": len(cases),
        "valid_reports": len(good),
        "correct_labels": sum(row.get("correct_label", False) for row in rows),
        "errors": len(rows) - len(good),
        "p50_seconds": statistics.median(latencies),
        "p95_seconds": latencies[int(0.95 * (len(latencies) - 1))],
        "input_tokens_recorded": sum(row.get("input_tokens") or 0 for row in rows),
        "output_tokens_recorded": sum(row.get("output_tokens") or 0 for row in rows),
        "thought_tokens_recorded": sum(row.get("thought_tokens") or 0 for row in rows),
        "usage_missing_on_errors": sum(row["status"] == "error" and "input_tokens" not in row for row in rows),
        "estimated_paid_usage_usd": round(recorded_cost, 6),
        "stop_reason": stop_reason,
        "cases_file": str(path),
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
