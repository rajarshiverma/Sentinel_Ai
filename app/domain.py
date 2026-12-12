"""Small, validated contracts for the fictional investigation lab."""

from datetime import datetime
from enum import StrEnum
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TransactionState(StrEnum):
    PENDING = "PENDING"
    SUCCESS = "SUCCESS"
    REVERSED = "REVERSED"
    UNKNOWN = "UNKNOWN"


CAUSE_LABELS = (
    "beneficiary_credit_confirmed", "reversal_confirmed", "duplicate_request_rejected",
    "ledger_imbalance", "settlement_mismatch", "cbs_outage", "eod_delay",
    "suspicious_access", "dr_lag", "insufficient_evidence",
)

NEXT_STEPS = (
    "request_authoritative_status", "reconcile_records", "check_original_transaction",
    "escalate_ledger_invariant", "reconcile_sources", "assess_recovery",
    "inspect_checkpoint", "escalate_soc", "verify_integrity",
)


class Evidence(StrictModel):
    id: str
    source: str
    observed_at: datetime
    detail: str

    @model_validator(mode="after")
    def require_utc(self):
        if self.observed_at.tzinfo is None or self.observed_at.utcoffset().total_seconds() != 0:
            raise ValueError("evidence time must be UTC")
        return self


class JournalEntry(StrictModel):
    account: str
    debit_paise: int = Field(default=0, ge=0)
    credit_paise: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def one_side(self):
        if (self.debit_paise > 0) == (self.credit_paise > 0):
            raise ValueError("entry must have exactly one positive side")
        return self


class Incident(StrictModel):
    id: str
    category: str
    transaction_id: str
    amount_paise: int = Field(ge=0)
    detected_at: datetime
    evidence: list[Evidence]
    journal: list[JournalEntry] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_evidence(self):
        if self.detected_at.tzinfo is None or self.detected_at.utcoffset().total_seconds() != 0:
            raise ValueError("detection time must be UTC")
        ids = [item.id for item in self.evidence]
        if len(ids) != len(set(ids)):
            raise ValueError("evidence IDs must be unique")
        return self


class Diagnosis(StrictModel):
    state: TransactionState
    cause: str
    confirmed: bool
    evidence_ids: list[str]
    next_step: str


def validate_diagnosis_evidence(diagnosis: Diagnosis, evidence: list[Evidence]) -> None:
    """Check the diagnosis against the available synthetic evidence."""
    known_ids = {item.id for item in evidence}
    if not diagnosis.evidence_ids or not set(diagnosis.evidence_ids) <= known_ids:
        raise ValueError("diagnosis cites missing evidence")
    if diagnosis.next_step not in NEXT_STEPS:
        raise ValueError("unapproved next step")
    if diagnosis.cause not in CAUSE_LABELS:
        raise ValueError("unrecognized cause label")
    cited = [item for item in evidence if item.id in diagnosis.evidence_ids]
    if diagnosis.cause == "cbs_outage" and not any("cbs unavailable" in item.detail.lower() for item in cited):
        raise ValueError("CBS outage lacks supporting evidence")
    all_text = " ".join(item.detail.lower() for item in evidence)
    switch_text = " ".join(item.detail.lower() for item in cited if item.source == "switch")
    ledger_text = " ".join(item.detail.lower() for item in cited if item.source == "ledger")
    if diagnosis.state == TransactionState.SUCCESS and "beneficiary credit confirmed" not in switch_text:
        raise ValueError("success lacks authoritative evidence")
    if diagnosis.state == TransactionState.REVERSED and "reversal confirmed" not in ledger_text:
        raise ValueError("reversal lacks authoritative evidence")
    if "switch timeout" in all_text and not any(
        ("beneficiary credit confirmed" in switch_text, "reversal confirmed" in ledger_text)
    ) and diagnosis.state != TransactionState.UNKNOWN:
        raise ValueError("timeout outcome must remain unknown")


class SourceTime(StrictModel):
    at: datetime
    source: str
    evidence_id: str | None = None

    @model_validator(mode="after")
    def require_utc(self):
        if self.at.tzinfo is None or self.at.utcoffset().total_seconds() != 0:
            raise ValueError("report time must be UTC")
        return self


class Amounts(StrictModel):
    value_at_risk_paise: int = Field(ge=0)
    confirmed_affected_paise: int | None = Field(default=None, ge=0)
    estimated_affected_paise: int | None = Field(default=None, ge=0)
    confirmed_loss_paise: int | None = Field(default=None, ge=0)
    total_exposure_unknown: bool = True


class ActionRecord(StrictModel):
    proposed: list[str] | None = None
    approved: list[str] = Field(default_factory=list)
    executed: list[str] = Field(default_factory=list)


class RunbookSelection(StrictModel):
    id: str = Field(min_length=1)
    version: str = Field(min_length=1)
    steps: tuple[str, ...] = Field(min_length=1)


class Report(StrictModel):
    incident_id: str
    session_id: str | None = None
    version: int = Field(default=1, ge=1)
    report_type: Literal["initial_summary", "operational_update"] = "initial_summary"
    runbook: RunbookSelection | None = None
    classification: str
    severity: Literal["UNASSESSED"] = "UNASSESSED"
    severity_rationale: str
    detected_at: SourceTime
    occurred_at: SourceTime | None = None
    updated_at: SourceTime | None = None
    affected_services: list[str] | None = None
    affected_channels: list[str] | None = None
    customer_count: int | None = Field(default=None, ge=0)
    transaction_count: int | None = Field(default=None, ge=0)
    amounts: Amounts
    transaction_states: dict[str, TransactionState]
    timeline: list[SourceTime]
    evidence_ids: list[str]
    diagnosis: Diagnosis
    hypotheses: list[str] = Field(default_factory=list)
    confirmed_cause: str | None = None
    confidence: float | None = Field(default=None, ge=0, le=1)
    uncertainty: str
    containment_actions: ActionRecord = Field(default_factory=ActionRecord)
    recovery_actions: ActionRecord = Field(default_factory=ActionRecord)
    owners: list[str] | None = None
    current_status: Literal["OPEN"] = "OPEN"
    reconciliation_backlog: int | None = Field(default=None, ge=0)
    rto_impact_seconds: int | None = Field(default=None, ge=0)
    rpo_impact_seconds: int | None = Field(default=None, ge=0)
    reportability_assessment: str | None = None
    policy_version: str | None = None
    notification_deadlines: dict[str, datetime] | None = None
    approval_status: Literal["PENDING_REVIEW"] = "PENDING_REVIEW"
    filing_status: Literal["NOT_FILED"] = "NOT_FILED"
    next_update_at: datetime | None = None
    lessons_capa: list[str] | None = None
    missing_facts: list[str] = Field(default_factory=list)
    human_review_required: bool = True

    @model_validator(mode="after")
    def check_report(self):
        if not self.evidence_ids or len(self.evidence_ids) != len(set(self.evidence_ids)):
            raise ValueError("report evidence IDs must be unique and nonempty")
        if set(self.diagnosis.evidence_ids) != set(self.evidence_ids):
            raise ValueError("report and diagnosis evidence IDs differ")
        if {item.evidence_id for item in self.timeline} != set(self.evidence_ids):
            raise ValueError("timeline and evidence IDs differ")
        if self.diagnosis.state == TransactionState.UNKNOWN and self.amounts.confirmed_loss_paise is not None:
            raise ValueError("unknown transaction outcome cannot establish confirmed loss")
        if self.confirmed_cause and not self.diagnosis.confirmed:
            raise ValueError("unconfirmed cause cannot be reported as confirmed")
        if self.confirmed_cause and self.confirmed_cause != self.diagnosis.cause:
            raise ValueError("confirmed cause differs from diagnosis")
        if self.notification_deadlines and any(
            value.tzinfo is None or value.utcoffset().total_seconds() != 0
            for value in self.notification_deadlines.values()
        ):
            raise ValueError("notification deadlines must be UTC")
        if self.next_update_at and (
            self.next_update_at.tzinfo is None or self.next_update_at.utcoffset().total_seconds() != 0
        ):
            raise ValueError("next update time must be UTC")
        optional = (
            "occurred_at", "updated_at", "affected_services", "affected_channels",
            "customer_count", "transaction_count", "confirmed_cause", "confidence",
            "owners", "reconciliation_backlog", "rto_impact_seconds", "rpo_impact_seconds",
            "reportability_assessment", "policy_version", "notification_deadlines",
            "next_update_at", "lessons_capa",
        )
        self.missing_facts = [name for name in optional if getattr(self, name) is None]
        self.missing_facts += [
            f"amounts.{name}" for name in (
                "confirmed_affected_paise", "estimated_affected_paise", "confirmed_loss_paise"
            ) if getattr(self.amounts, name) is None
        ]
        if self.containment_actions.proposed is None:
            self.missing_facts.append("containment_actions.proposed")
        if self.recovery_actions.proposed is None:
            self.missing_facts.append("recovery_actions.proposed")
        if self.classification == "upi_timeout" and self.diagnosis.state == TransactionState.UNKNOWN:
            self.missing_facts.append("beneficiary_outcome")
        return self


class PartialReport(StrictModel):
    incident_id: str
    session_id: str | None = None
    report_type: Literal["partial_summary"] = "partial_summary"
    runbook: RunbookSelection | None = None
    classification: str
    detected_at: SourceTime
    value_at_risk_paise: int = Field(ge=0)
    evidence_ids: list[str]
    diagnosis: None = None
    failure_kind: Literal["timeout", "investigation_failed", "context_budget_exceeded", "context_count_failed"]
    escalation: Literal["manual_investigation"] = "manual_investigation"
    human_review_required: bool = True
