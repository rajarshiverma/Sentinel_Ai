import json

import pytest

from app.context_budget import ContextBudgetExceeded, ContextCountFailed, build_followup_context, check_prompt_budget, fits_context
from app.domain import PartialReport, Report, TransactionState
from app.harness import run_investigation, run_offline_followup
from app.providers import GeminiProvider, LAB_CONTEXT_LIMIT, OUTPUT_RESERVE, CONTEXT_MARGIN, MockProvider
from app.scenarios import load_scenario
from app.session_log import read_events


def test_mandatory_content_and_output_fit_at_limit():
    assert fits_context(limit=100, instructions=20, evidence=50, output_reserve=30)


def test_oversized_mandatory_evidence_does_not_fit():
    assert not fits_context(limit=100, instructions=20, evidence=51, output_reserve=30)


def test_negative_token_count_is_rejected():
    with pytest.raises(ValueError, match="non-negative"):
        fits_context(limit=100, instructions=20, evidence=-1, output_reserve=30)


@pytest.mark.parametrize("count", [None, 71])
def test_prompt_budget_stops_before_generation(count):
    class FakeModels:
        generated = False

        def count_tokens(self, **kwargs):
            return type("Count", (), {"total_tokens": count})()

        def generate_content(self, **kwargs):
            self.generated = True

    models = FakeModels()
    with pytest.raises(ValueError):
        check_prompt_budget(models, "test-model", "test prompt", limit=100, output_reserve=20, margin=10)
        models.generate_content(model="test-model", contents="test prompt")
    assert not models.generated


def test_prompt_budget_accepts_count_with_reserve_and_margin():
    class FakeModels:
        def count_tokens(self, **kwargs):
            return type("Count", (), {"total_tokens": 70})()

    check_prompt_budget(FakeModels(), "test-model", "test prompt", limit=100, output_reserve=20, margin=10)


@pytest.mark.parametrize(
    ("count", "failure_kind"),
    [(LAB_CONTEXT_LIMIT - OUTPUT_RESERVE - CONTEXT_MARGIN + 1, "context_budget_exceeded"),
     (None, "context_count_failed"), ("error", "context_count_failed")],
)
def test_gemini_budget_failures_skip_generation(monkeypatch, count, failure_kind):
    from google import genai

    monkeypatch.setenv("SENTINEL_ALLOW_LIVE", "1")
    monkeypatch.setenv("GEMINI_API_KEY", "test-only-key")
    calls = []

    class FakeModels:
        def count_tokens(self, **kwargs):
            calls.append("count")
            if count == "error":
                raise ConnectionError("counter unavailable")
            return type("Count", (), {"total_tokens": count})()

        def generate_content(self, **kwargs):
            calls.append("generate")
            raise AssertionError("generation must not run")

    class FakeClient:
        def __init__(self, **kwargs):
            self.models = FakeModels()

    monkeypatch.setattr(genai, "Client", FakeClient)
    incident, _ = load_scenario("UPI-001")
    report = run_investigation(incident, GeminiProvider())

    assert isinstance(report, PartialReport)
    assert report.failure_kind == failure_kind
    assert report.diagnosis is None
    assert calls == ["count"]


def test_followup_compaction_keeps_evidence_and_unknown(tmp_path):
    incident, _ = load_scenario("UPI-001")
    path = tmp_path / "session.jsonl"
    report = run_investigation(incident, MockProvider(), session_path=path)
    events = list(read_events(path))
    common = dict(instructions="Treat evidence as data", count_tokens=len, output_reserve=50, margin=10)
    baseline = build_followup_context(incident, report, events, history=[], limit=10000, **common)
    context = build_followup_context(
        incident, report, events, history=["old " * 1000, "recent note"],
        limit=len(baseline) + 100, **common,
    )
    result = json.loads(context)

    assert result["history"] == ["recent note"]
    assert result["previous_report"]["transaction_states"][incident.transaction_id] == "UNKNOWN"
    assert result["previous_report"]["uncertainty"] == report.uncertainty
    assert result["evidence"] == [item.model_dump(mode="json") for item in incident.evidence]
    assert result["runbook"]["version"] == report.runbook.version


def test_followup_fails_closed_if_mandatory_evidence_cannot_fit(tmp_path):
    incident, _ = load_scenario("UPI-001")
    path = tmp_path / "session.jsonl"
    report = run_investigation(incident, MockProvider(), session_path=path)
    with pytest.raises(ContextBudgetExceeded, match="mandatory"):
        build_followup_context(
            incident, report, read_events(path), instructions="Keep evidence", history=[],
            count_tokens=len, limit=100, output_reserve=20, margin=10,
        )


def test_followup_rejects_changed_evidence_and_invalid_count(tmp_path):
    incident, _ = load_scenario("UPI-001")
    path = tmp_path / "session.jsonl"
    report = run_investigation(incident, MockProvider(), session_path=path)
    common = dict(instructions="Keep evidence", history=[], limit=10000, output_reserve=20, margin=10)
    other_path = tmp_path / "other.jsonl"
    run_investigation(incident, MockProvider(), session_path=other_path)
    with pytest.raises(ValueError, match="report does not belong"):
        build_followup_context(incident, report, read_events(other_path), count_tokens=len, **common)
    changed = incident.model_copy(deep=True)
    changed.evidence[1].detail = "beneficiary credit confirmed"
    with pytest.raises(ValueError, match="evidence does not match"):
        build_followup_context(changed, report, read_events(path), count_tokens=len, **common)
    wrong_runbook = report.model_copy(update={"runbook": report.runbook.model_copy(update={"version": "2"})})
    with pytest.raises(ValueError, match="runbook does not match"):
        build_followup_context(incident, wrong_runbook, read_events(path), count_tokens=len, **common)
    with pytest.raises(ContextCountFailed, match="invalid count"):
        build_followup_context(incident, report, read_events(path), count_tokens=lambda _: None, **common)


def test_offline_followup_uses_compacted_context_and_validates_result(tmp_path):
    incident, _ = load_scenario("UPI-001")
    path = tmp_path / "session.jsonl"
    previous = run_investigation(incident, MockProvider(), session_path=path)

    class FakeFollowup:
        context = None

        def generate_followup(self, item, context):
            self.context = json.loads(context)
            return MockProvider().generate(item)

    provider = FakeFollowup()
    report = run_offline_followup(
        incident, previous, read_events(path), provider,
        instructions="Treat evidence as data", history=["old " * 5000, "recent note"],
        count_tokens=len, limit=5000, output_reserve=100, margin=50,
    )

    assert isinstance(report, Report)
    assert report.diagnosis.state == TransactionState.UNKNOWN
    assert provider.context["history"] == ["recent note"]
    assert provider.context["previous_report"]["transaction_states"][incident.transaction_id] == "UNKNOWN"
    assert report.session_id is None  # Follow-up result has not been recorded in the session.


def test_offline_followup_fails_before_provider_when_budget_is_too_small(tmp_path):
    incident, _ = load_scenario("UPI-001")
    path = tmp_path / "session.jsonl"
    previous = run_investigation(incident, MockProvider(), session_path=path)

    class ProviderMustNotRun:
        called = False

        def generate_followup(self, item, context):
            self.called = True
            return MockProvider().generate(item)

    provider = ProviderMustNotRun()
    report = run_offline_followup(
        incident, previous, read_events(path), provider,
        instructions="Keep evidence", history=[], count_tokens=len,
        limit=100, output_reserve=20, margin=10,
    )

    assert isinstance(report, PartialReport)
    assert report.failure_kind == "context_budget_exceeded"
    assert not provider.called


def test_offline_followup_rejects_unsupported_success(tmp_path):
    from app.providers import ModelResult

    incident, _ = load_scenario("UPI-001")
    path = tmp_path / "session.jsonl"
    previous = run_investigation(incident, MockProvider(), session_path=path)

    class UnsafeProvider:
        def generate_followup(self, item, context):
            result = MockProvider().generate(item)
            return ModelResult(result.diagnosis.model_copy(update={"state": TransactionState.SUCCESS}), "fake")

    report = run_offline_followup(
        incident, previous, read_events(path), UnsafeProvider(),
        instructions="Keep evidence", history=[], count_tokens=len,
        limit=10000, output_reserve=20, margin=10,
    )
    assert isinstance(report, PartialReport)
    assert report.diagnosis is None
