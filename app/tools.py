"""Read-only evidence access. The model cannot choose arbitrary files or queries."""

from app.domain import Incident


def _read(incident: Incident, source: str) -> list[dict]:
    return [item.model_dump(mode="json") for item in incident.evidence if item.source == source]


def get_logs(incident: Incident) -> list[dict]:
    return _read(incident, "log")


def get_transaction_status(incident: Incident) -> list[dict]:
    return _read(incident, "switch")


def get_ledger_entries(incident: Incident) -> list[dict]:
    return _read(incident, "ledger")
