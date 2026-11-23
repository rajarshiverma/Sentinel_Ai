from fastapi import FastAPI, HTTPException

from app.domain import PartialReport, Report
from app.investigate import investigate_or_escalate
from app.providers import MockProvider
from app.scenarios import load_scenario

app = FastAPI(title="SentinelAI synthetic banking lab")


@app.get("/incidents/{incident_id}/report", response_model=Report | PartialReport)
def report(incident_id: str) -> Report | PartialReport:
    try:
        incident, _ = load_scenario(incident_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="incident not found") from None
    return investigate_or_escalate(incident, MockProvider())
