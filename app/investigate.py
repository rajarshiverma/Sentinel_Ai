"""Deterministic safety checks independent of the provider."""

from app.domain import CAUSE_LABELS, NEXT_STEPS, Amounts, Incident, PartialReport, Report, SourceTime, TransactionState
from app.context_budget import ContextBudgetExceeded, ContextCountFailed
from app.ledger import journal_balanced
from app.providers import ModelProvider


def investigate(incident: Incident, provider: ModelProvider) -> Report:
    result = provider.generate(incident)
    diagnosis = result.diagnosis
    known_ids = {item.id for item in incident.evidence}
    if not diagnosis.evidence_ids or not set(diagnosis.evidence_ids) <= known_ids:
        raise ValueError("diagnosis cites missing evidence")
    if diagnosis.next_step not in NEXT_STEPS:
        raise ValueError("unapproved next step")
    if diagnosis.cause not in CAUSE_LABELS:
        raise ValueError("unrecognized cause label")
    evidence_text = " ".join(item.detail.lower() for item in incident.evidence)
    cited = [item for item in incident.evidence if item.id in diagnosis.evidence_ids]
    if diagnosis.cause == "cbs_outage" and not any("cbs unavailable" in item.detail.lower() for item in cited):
        raise ValueError("CBS outage lacks supporting evidence")
    switch_text = " ".join(item.detail.lower() for item in cited if item.source == "switch")
    ledger_text = " ".join(item.detail.lower() for item in cited if item.source == "ledger")
    if incident.journal and not journal_balanced(incident.journal):
        raise ValueError("journal is imbalanced; escalate before reporting")
    if diagnosis.state == TransactionState.SUCCESS and "beneficiary credit confirmed" not in switch_text:
        raise ValueError("success lacks authoritative evidence")
    if diagnosis.state == TransactionState.REVERSED and "reversal confirmed" not in ledger_text:
        raise ValueError("reversal lacks authoritative evidence")
    if "switch timeout" in evidence_text and not any(
        ("beneficiary credit confirmed" in switch_text, "reversal confirmed" in ledger_text)
    ) and diagnosis.state != TransactionState.UNKNOWN:
        raise ValueError("timeout outcome must remain unknown")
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
