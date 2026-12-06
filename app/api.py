from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException

from app.domain import PartialReport, Report
from app.harness import run_investigation
from app.investigate import partial_report
from app.providers import MockProvider
from app.scenarios import load_scenario

app = FastAPI(title="SentinelAI synthetic banking lab")
SESSION_DIR = Path(".sentinel_sessions")


@app.get("/incidents/{incident_id}/report", response_model=Report | PartialReport)
def report(incident_id: str) -> Report | PartialReport:
    try:
        incident, _ = load_scenario(incident_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="incident not found") from None
    try:
        SESSION_DIR.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        return partial_report(incident, error)
    session_path = SESSION_DIR / f"{uuid4().hex}.jsonl"
    return run_investigation(incident, MockProvider(), session_path=session_path)
