"""Read the allowed evidence before asking a provider for a diagnosis."""

from app import tools
from app.domain import Evidence, Incident, PartialReport, Report
from app.investigate import investigate, partial_report
from app.providers import ModelProvider


def run_investigation(incident: Incident, provider: ModelProvider) -> Report | PartialReport:
    try:
        found = []
        for source, read in (
            ("ledger", tools.get_ledger_entries),
            ("switch", tools.get_transaction_status),
            ("log", tools.get_logs),
        ):
            for record in read(incident):
                evidence = Evidence.model_validate(record)
                if evidence.source != source:
                    raise ValueError("tool returned evidence from the wrong source")
                found.append(evidence)

        by_id = {item.id: item for item in found}
        if len(by_id) != len(found) or set(by_id) != {item.id for item in incident.evidence}:
            raise ValueError("tool evidence snapshot is incomplete")
        ordered = [by_id[item.id] for item in incident.evidence]
        prepared = incident.model_copy(update={"evidence": ordered})
        return investigate(prepared, provider)
    except Exception as error:
        return partial_report(incident, error)
