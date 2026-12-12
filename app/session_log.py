"""Append and replay synthetic session events as JSON lines."""

import json
from collections.abc import Iterable, Iterator
from pathlib import Path

from app.domain import Evidence, Report, RunbookSelection, validate_diagnosis_evidence


def append_event(path: Path, event: dict[str, object]) -> None:
    line = json.dumps(event) + "\n"
    with path.open("a", encoding="utf-8", newline="\n") as file:
        file.write(line)


def read_events(path: Path) -> Iterator[dict[str, object]]:
    with path.open(encoding="utf-8") as file:
        for line in file:
            event = json.loads(line)
            if not isinstance(event, dict):
                raise ValueError("session event must be a JSON object")
            yield event


def tool_attempt_status(events: Iterable[dict[str, object]], attempt_id: str) -> str:
    """Reconstruct one tool attempt's status from its ordered events."""
    status = "not_started"
    for event in events:
        if event.get("attempt_id") != attempt_id:
            continue
        kind = event.get("type")
        if kind == "tool_started" and status == "not_started":
            status = "started"
        elif kind in ("tool_finished", "tool_failed") and status == "started":
            status = "finished" if kind == "tool_finished" else "failed"
        else:
            raise ValueError(f"invalid event order for attempt {attempt_id}")
    return status


def replay_tool_result(events: Iterable[dict[str, object]], attempt_id: str) -> list[Evidence]:
    """Return validated evidence only for a recorded completed attempt."""
    attempt_events = [event for event in events if event.get("attempt_id") == attempt_id]
    if tool_attempt_status(attempt_events, attempt_id) != "finished":
        raise ValueError("tool attempt has no recorded result")
    records = attempt_events[-1].get("records")
    if not isinstance(records, list):
        raise ValueError("completed attempt is missing records")
    return [Evidence.model_validate(record) for record in records]


def _validate_recorded_report(report: Report, session_id: str, incident_id: str, runbook, attempts: dict) -> None:
    if report.session_id != session_id or report.incident_id != incident_id:
        raise ValueError("recorded report does not match session")
    expected_runbook = report.runbook.model_dump(mode="json") if report.runbook else None
    if expected_runbook != runbook:
        raise ValueError("recorded report runbook does not match session")
    if len(report.transaction_states) != 1 or next(iter(report.transaction_states.values())) != report.diagnosis.state:
        raise ValueError("recorded report transaction state does not match diagnosis")
    evidence = []
    for attempt in attempts.values():
        if attempt["status"] == "finished":
            evidence.extend(Evidence.model_validate(item) for item in attempt["records"])
    if len({item.id for item in evidence}) != len(evidence):
        raise ValueError("duplicate recorded evidence")
    validate_diagnosis_evidence(report.diagnosis, evidence)


def replay_session(events: Iterable[dict[str, object]]) -> dict[str, object]:
    """Reconstruct recorded attempts without rerunning tools or the provider."""
    session_id = incident_id = None
    runbook = None
    attempts = {}
    followups = {}
    reports = {}
    for event in events:
        current_session = event.get("session_id")
        current_incident = event.get("incident_id")
        if not all(isinstance(value, str) and value for value in (current_session, current_incident)):
            raise ValueError("session and incident IDs are required")
        if session_id is None:
            session_id, incident_id = current_session, current_incident
        elif (session_id, incident_id) != (current_session, current_incident):
            raise ValueError("events belong to different sessions or incidents")

        kind = event.get("type")
        if kind == "runbook_selected":
            if runbook is not None or attempts:
                raise ValueError("invalid runbook selection order")
            runbook = RunbookSelection.model_validate(event.get("runbook")).model_dump(mode="json")
            continue
        if kind == "initial_report":
            if reports or followups or not attempts or any(item["status"] != "finished" for item in attempts.values()):
                raise ValueError("invalid initial report order")
            result = Report.model_validate(event.get("report"))
            if result.version != 1 or result.report_type != "initial_summary":
                raise ValueError("invalid initial report version")
            _validate_recorded_report(result, session_id, incident_id, runbook, attempts)
            reports[result.version] = result.model_dump(mode="json")
            continue
        if kind in {"followup_started", "followup_finished", "followup_failed"}:
            if not reports:
                raise ValueError("follow-up has no recorded initial report")
            followup_id = event.get("followup_id")
            if not isinstance(followup_id, str) or not followup_id:
                raise ValueError("invalid follow-up ID")
            if kind == "followup_started" and followup_id not in followups:
                parent_version = event.get("parent_version")
                if (type(parent_version) is not int or parent_version != max(reports)
                        or any(item["status"] == "started" for item in followups.values())):
                    raise ValueError("stale or unresolved follow-up parent")
                followups[followup_id] = {"status": "started", "parent_version": parent_version}
            elif followup_id in followups and followups[followup_id]["status"] == "started":
                if kind == "followup_finished":
                    result = Report.model_validate(event.get("report"))
                    _validate_recorded_report(result, session_id, incident_id, runbook, attempts)
                    if (result.version != followups[followup_id]["parent_version"] + 1
                            or result.report_type != "operational_update" or result.version in reports):
                        raise ValueError("invalid follow-up report version")
                    reports[result.version] = result.model_dump(mode="json")
                    followups[followup_id].update(status="finished", report=result.model_dump(mode="json"))
                elif kind == "followup_failed":
                    followups[followup_id].update(status="failed", failure_kind=event.get("failure_kind"),
                                                  failure_stage=event.get("failure_stage"))
                else:
                    raise ValueError("invalid follow-up event order")
            else:
                raise ValueError("invalid follow-up event order")
            continue
        attempt_id, source = event.get("attempt_id"), event.get("source")
        if not isinstance(attempt_id, str) or not attempt_id or source not in {"ledger", "switch", "log"}:
            raise ValueError("invalid tool attempt")
        if kind == "tool_started" and attempt_id not in attempts:
            attempts[attempt_id] = {"source": source, "status": "started"}
        elif kind in {"tool_finished", "tool_failed"} and attempt_id in attempts:
            attempt = attempts[attempt_id]
            if attempt["status"] != "started" or attempt["source"] != source:
                raise ValueError("invalid tool event order or source")
            if kind == "tool_finished":
                records = event.get("records")
                if not isinstance(records, list):
                    raise ValueError("completed attempt is missing records")
                evidence = [Evidence.model_validate(item) for item in records]
                if any(item.source != source for item in evidence):
                    raise ValueError("tool evidence source mismatch")
                attempt.update(status="finished", records=[item.model_dump(mode="json") for item in evidence])
            else:
                attempt.update(status="failed", failure_stage=event.get("failure_stage"))
        else:
            raise ValueError("invalid tool event order or type")
    if session_id is None:
        raise ValueError("session contains no events")
    return {"session_id": session_id, "incident_id": incident_id, "runbook": runbook,
            "attempts": attempts, "followups": followups, "reports": reports}


def compact_session(events: Iterable[dict[str, object]], report: Report) -> dict[str, object]:
    """Build a reference summary from a completed report and its recorded evidence."""
    recorded = list(events)
    session = replay_session(recorded)
    recorded_report = session["reports"].get(report.version)
    if recorded_report is None or report.model_dump(mode="json") != recorded_report:
        raise ValueError("report does not match a recorded report")
    evidence = {}
    for event in recorded:
        if event.get("type") != "tool_finished":
            continue
        if event.get("incident_id") != report.incident_id:
            raise ValueError("session incident does not match report")
        attempt_id = event.get("attempt_id")
        if not isinstance(attempt_id, str):
            raise ValueError("missing attempt ID")
        for item in replay_tool_result(recorded, attempt_id):
            if item.source != event.get("source") or item.id in evidence:
                raise ValueError("invalid or duplicate evidence")
            evidence[item.id] = item

    if set(report.evidence_ids) - evidence.keys():
        raise ValueError("report evidence is missing from session")
    return {
        "incident_id": report.incident_id,
        "transaction_states": {key: state.value for key, state in report.transaction_states.items()},
        "uncertainty": report.uncertainty,
        "evidence": [
            {"id": evidence[item_id].id, "source": evidence[item_id].source,
             "observed_at": evidence[item_id].observed_at.isoformat()}
            for item_id in report.evidence_ids
        ],
    }
