"""Check a Gemini prompt against the synthetic lab's context budget."""

import json
from collections.abc import Callable, Iterable

from app.domain import Evidence, Incident, Report
from app.session_log import compact_session, replay_session


class ContextBudgetExceeded(ValueError):
    pass


class ContextCountFailed(ValueError):
    pass


def fits_context(limit: int, instructions: int, evidence: int, output_reserve: int) -> bool:
    """Check whether mandatory input and reserved output fit together."""
    values = (limit, instructions, evidence, output_reserve)
    if any(type(value) is not int or value < 0 for value in values):
        raise ValueError("token counts must be non-negative integers")
    return instructions + evidence + output_reserve <= limit


def count_prompt_tokens(models, model: str, prompt: str) -> int:
    """Count the supplied prompt using a Gemini-compatible models client."""
    try:
        count = models.count_tokens(model=model, contents=prompt).total_tokens
    except Exception as error:
        raise ContextCountFailed("token counting failed") from error
    if type(count) is not int or count < 0:
        raise ContextCountFailed("token counter returned an invalid count")
    return count


def check_prompt_budget(models, model: str, prompt: str, *, limit: int, output_reserve: int, margin: int) -> None:
    """Reject prompts that cannot fit the supplied budget."""
    count = count_prompt_tokens(models, model, prompt)
    if not fits_context(limit, count, margin, output_reserve):
        raise ContextBudgetExceeded("context budget exceeded")


def build_followup_context(
    incident: Incident, report: Report, events: Iterable[dict[str, object]], *,
    instructions: str, history: list[str], count_tokens: Callable[[str], int],
    limit: int, output_reserve: int, margin: int,
) -> str:
    """Build bounded synthetic follow-up context from recorded evidence and a prior report."""
    recorded = list(events)
    session = replay_session(recorded)
    if session["incident_id"] != incident.id or report.incident_id != incident.id:
        raise ValueError("incident does not match session and report")
    if report.session_id != session["session_id"]:
        raise ValueError("report does not belong to session")
    if not session["reports"] or report.version != max(session["reports"]):
        raise ValueError("stale or unrecorded report version")
    if report.transaction_states != {incident.transaction_id: report.diagnosis.state}:
        raise ValueError("report transaction state does not match diagnosis")
    report_runbook = report.runbook.model_dump(mode="json") if report.runbook else None
    if session["runbook"] != report_runbook:
        raise ValueError("report runbook does not match session")

    saved = {}
    for attempt in session["attempts"].values():
        for record in attempt.get("records", []):
            item = Evidence.model_validate(record)
            if item.id in saved:
                raise ValueError("duplicate recorded evidence")
            saved[item.id] = item
    if saved != {item.id: item for item in incident.evidence}:
        raise ValueError("mandatory evidence does not match session")

    payload = {
        "instructions": instructions,
        "incident": {"id": incident.id, "transaction_id": incident.transaction_id, "amount_paise": incident.amount_paise},
        "evidence": [item.model_dump(mode="json") for item in incident.evidence],
        "previous_report": compact_session(recorded, report),
        "runbook": session["runbook"],
        "history": [],
    }

    def serialize_and_check() -> tuple[str, bool]:
        text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        try:
            count = count_tokens(text)
        except Exception as error:
            raise ContextCountFailed("token counting failed") from error
        if type(count) is not int or count < 0:
            raise ContextCountFailed("token counter returned an invalid count")
        return text, fits_context(limit, count, margin, output_reserve)

    text, fits = serialize_and_check()
    if not fits:
        raise ContextBudgetExceeded("mandatory context exceeds budget")
    for item in reversed(history):
        payload["history"].insert(0, item)
        candidate, fits = serialize_and_check()
        if fits:
            text = candidate
        else:
            payload["history"].pop(0)
    return text
