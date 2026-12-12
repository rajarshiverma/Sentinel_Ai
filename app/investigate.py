"""Deterministic safety checks independent of the provider."""

from app.domain import Amounts, Incident, PartialReport, Report, SourceTime, TransactionState, validate_diagnosis_evidence
from app.context_budget import ContextBudgetExceeded, ContextCountFailed
from app.ledger import journal_balanced
from app.providers import ModelProvider


def investigate(incident: Incident, provider: ModelProvider) -> Report:
    result = provider.generate(incident)
    diagnosis = result.diagnosis
    validate_diagnosis_evidence(diagnosis, incident.evidence)
    cited = [item for item in incident.evidence if item.id in diagnosis.evidence_ids]
    if incident.journal and not journal_balanced(incident.journal):
        raise ValueError("journal is imbalanced; escalate before reporting")
    upi_service = incident.category in {"upi_timeout", "duplicate_request"}
    return Report(
        incident_id=incident.id,
        classification=incident.category,
        severity_rationale="Customer impact and confirmed loss are not established",
        detected_at=SourceTime(at=incident.detected_at, source="scenario_fixture"),
        affected_services=["UPI payments"] if upi_service else None,
        affected_channels=["UPI"] if upi_service else None,
        amounts=Amounts(value_at_risk_paise=incident.amount_paise),
        transaction_states={incident.transaction_id: diagnosis.state},
        timeline=[SourceTime(at=item.observed_at, source=item.source, evidence_id=item.id)
                  for item in cited],
        evidence_ids=diagnosis.evidence_ids,
        diagnosis=diagnosis,
        hypotheses=[diagnosis.cause] if not diagnosis.confirmed
                   and diagnosis.cause != "insufficient_evidence" else [],
        confirmed_cause=diagnosis.cause if diagnosis.confirmed else None,
        uncertainty="Transaction outcome is not authoritative" if diagnosis.state == TransactionState.UNKNOWN
                    else "Confidence has not been quantified",
    )


def partial_report(incident: Incident, error: Exception) -> PartialReport:
    return PartialReport(
        incident_id=incident.id,
        classification=incident.category,
        detected_at=SourceTime(at=incident.detected_at, source="scenario_fixture"),
        value_at_risk_paise=incident.amount_paise,
        evidence_ids=[item.id for item in incident.evidence],
        failure_kind="context_budget_exceeded" if isinstance(error, ContextBudgetExceeded)
                     else "context_count_failed" if isinstance(error, ContextCountFailed)
                     else "timeout" if isinstance(error, TimeoutError)
                     or getattr(error, "status", None) == "DEADLINE_EXCEEDED" else "investigation_failed",
    )


def investigate_or_escalate(incident: Incident, provider: ModelProvider) -> Report | PartialReport:
    try:
        return investigate(incident, provider)
    except Exception as error:
        return partial_report(incident, error)
