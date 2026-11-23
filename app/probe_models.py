"""One live synthetic request per named Gemini model; no automatic fallback."""

import argparse
import json
import os
import time

from app.investigate import investigate
from app.providers import GeminiProvider, ModelResult
from app.scenarios import load_scenario


ALLOWED_MODELS = (
    "gemini-2.0-flash",
    "gemini-2.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.8-flash",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=ALLOWED_MODELS)
    parser.add_argument("--live", action="store_true", help="Make one API request")
    args = parser.parse_args()
    if not args.live:
        parser.error("add --live to make the request")

    incident, expected = load_scenario("UPI-001")
    os.environ["SENTINEL_ALLOW_LIVE"] = "1"
    started = time.perf_counter()
    stage = "generation"
    try:
        result = GeminiProvider(model_id=args.model).generate(incident)
        stage = "validation"
        report = investigate(incident, _FixedProvider(result))
        output = {
            "model": args.model, "status": "valid_report",
            "state": report.diagnosis.state.value,
            "cause": report.diagnosis.cause,
            "expected_match": report.diagnosis.state.value == expected["state"]
                              and report.diagnosis.cause == expected["cause"],
            "input_tokens": result.input_tokens,
            "output_tokens": result.output_tokens,
        }
    except Exception as error:
        output = {
            "model": args.model, "status": "error",
            "stage": stage,
            "error_type": type(error).__name__,
            "http_status": getattr(error, "status", None),
        }
        if stage == "validation":
            output["validation_reason"] = str(error)
            output["diagnosis"] = result.diagnosis.model_dump(mode="json")
            output["input_tokens"] = result.input_tokens
            output["output_tokens"] = result.output_tokens
    output["elapsed_seconds"] = round(time.perf_counter() - started, 2)
    print(json.dumps(output))


class _FixedProvider:
    def __init__(self, result: ModelResult):
        self.result = result

    def generate(self, _):
        return self.result


if __name__ == "__main__":
    main()
