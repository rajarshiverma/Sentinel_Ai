"""Read the allowed evidence before asking a provider for a diagnosis."""

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from app import tools
from app.context_budget import fits_context
from app.domain import Evidence, Incident, PartialReport, Report
from app.investigate import investigate, partial_report
from app.providers import ModelProvider
from app.session_log import append_event


def run_with_practice_budget(
    incident: Incident, provider: ModelProvider, *,
    limit: int, instructions: int, evidence: int, output_reserve: int,
) -> Report | PartialReport:
    """Demonstrate a budget gate using supplied counts, not a model tokenizer."""
    try:
        if not fits_context(limit, instructions, evidence, output_reserve):
            raise ValueError("context budget exceeded")
    except ValueError as error:
        return partial_report(incident, error)
    return run_investigation(incident, provider)


def run_investigation(
    incident: Incident, provider: ModelProvider, *, session_path: Path | None = None
) -> Report | PartialReport:
    session_id = uuid4().hex if session_path else None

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
        return investigate(prepared, provider)
    except Exception as error:
        return partial_report(incident, error)
