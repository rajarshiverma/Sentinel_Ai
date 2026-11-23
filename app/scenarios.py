import json
from pathlib import Path

from app.domain import Incident

SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "development.json"


def _expand(case: dict) -> tuple[Incident, dict]:
    incident = Incident.model_validate({
        "id": case["id"], "category": case["category"],
        "transaction_id": f"TX-{case['id']}", "amount_paise": case["amount_paise"],
        "detected_at": "2026-11-14T10:00:00Z",
        "journal": case.get("journal", []),
        "evidence": [
            {"id": f"{case['id']}-E{index}", "source": source,
             "observed_at": "2026-11-14T09:59:00Z", "detail": detail}
            for index, (source, detail) in enumerate(case["evidence"], 1)
        ],
    })
    return incident, case["expected"]


def load_scenario(incident_id: str) -> tuple[Incident, dict]:
    cases = json.loads(SCENARIOS.read_text(encoding="utf-8"))
    for case in cases:
        if case["id"] == incident_id:
            return _expand(case)
    raise FileNotFoundError(incident_id)


def all_scenarios() -> list[tuple[Incident, dict]]:
    return [_expand(case) for case in json.loads(SCENARIOS.read_text(encoding="utf-8"))]
