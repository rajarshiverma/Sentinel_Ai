"""Read explicitly versioned fictional runbooks."""

import json
from pathlib import Path

RUNBOOKS = Path(__file__).resolve().parent.parent / "scenarios" / "runbooks.json"


def load_runbook(runbook_id: str, version: str) -> dict:
    runbooks = json.loads(RUNBOOKS.read_text(encoding="utf-8"))
    matches = [item for item in runbooks if item["id"] == runbook_id and item["version"] == version]
    if len(matches) != 1:
        raise ValueError("runbook version must exist exactly once")
    return matches[0]
