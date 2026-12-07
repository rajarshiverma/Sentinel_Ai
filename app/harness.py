"""Read the allowed evidence before asking a provider for a diagnosis."""

from datetime import datetime, timezone
from pathlib import Path
from collections.abc import Callable, Iterable
from typing import Protocol
from uuid import uuid4

from app import tools
from app.context_budget import build_followup_context
from app.domain import Evidence, Incident, PartialReport, Report, RunbookSelection
from app.investigate import investigate, partial_report
from app.providers import ModelProvider, ModelResult
from app.runbooks import load_runbook
from app.session_log import append_event


class FollowupProvider(Protocol):
    def generate_followup(self, incident: Incident, context: str) -> ModelResult: ...


def run_offline_followup(
    incident: Incident, previous: Report, events: Iterable[dict[str, object]], provider: FollowupProvider, *,
    instructions: str, history: list[str], count_tokens: Callable[[str], int],
    limit: int, output_reserve: int, margin: int,
) -> Report | PartialReport:
    """Exercise follow-up context and validation with an offline provider."""
    try:
        context = build_followup_context(
            incident, previous, events, instructions=instructions, history=history,
            count_tokens=count_tokens, limit=limit, output_reserve=output_reserve, margin=margin,
        )

        class FollowupAdapter:
            def generate(self, item: Incident) -> ModelResult:
                return provider.generate_followup(item, context)

        return investigate(incident, FollowupAdapter()).model_copy(update={"runbook": previous.runbook})
    except Exception as error:
        return partial_report(incident, error).model_copy(update={"runbook": previous.runbook})


def run_investigation(
    incident: Incident, provider: ModelProvider, *, session_path: Path | None = None,
    runbook_version: str = "1",
) -> Report | PartialReport:
    session_id = uuid4().hex if session_path else None
    runbook = None

    def record(
        kind: str, source: str, result: list[Evidence] | None = None,
        failure_stage: str | None = None,
    ) -> None:
        if session_path is not None:
            event = {
                "type": kind,
                "schema_version": 1,
                "session_id": session_id,
                "incident_id": incident.id,
                "attempt_id": f"{session_id}:{source}:1",
                "source": source,
                "at": datetime.now(timezone.utc).isoformat(),
                "actor": "harness",
            }
            if result is not None:
                event["records"] = [item.model_dump(mode="json") for item in result]
            if failure_stage is not None:
                event["failure_stage"] = failure_stage
            append_event(session_path, event)

    try:
        if incident.category == "upi_timeout":
            runbook = RunbookSelection.model_validate(load_runbook("upi-timeout", runbook_version))
            if session_path is not None:
                append_event(session_path, {
                    "type": "runbook_selected", "schema_version": 1,
                    "session_id": session_id, "incident_id": incident.id,
                    "at": datetime.now(timezone.utc).isoformat(), "actor": "harness",
                    "runbook": runbook.model_dump(mode="json"),
                })
        found = []
        for source, read in (
            ("ledger", tools.get_ledger_entries),
            ("switch", tools.get_transaction_status),
            ("log", tools.get_logs),
        ):
            record("tool_started", source)
            try:
                records = read(incident)
            except Exception:
                record("tool_failed", source, failure_stage="read")
                raise
            try:
                validated = [Evidence.model_validate(item) for item in records]
                if any(item.source != source for item in validated):
                    raise ValueError("tool returned evidence from the wrong source")
            except Exception:
                record("tool_failed", source, failure_stage="validation")
                raise
            record("tool_finished", source, result=validated)
            found.extend(validated)

        by_id = {item.id: item for item in found}
        if len(by_id) != len(found) or set(by_id) != {item.id for item in incident.evidence}:
            raise ValueError("tool evidence snapshot is incomplete")
        ordered = [by_id[item.id] for item in incident.evidence]
        prepared = incident.model_copy(update={"evidence": ordered})
        return investigate(prepared, provider).model_copy(update={"runbook": runbook, "session_id": session_id})
    except Exception as error:
        return partial_report(incident, error).model_copy(update={"runbook": runbook, "session_id": session_id})
