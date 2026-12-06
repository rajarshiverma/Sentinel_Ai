from types import SimpleNamespace

import pytest

from app.claude_provider import ClaudeProvider
from app.domain import Diagnosis, PartialReport, Report, TransactionState
from app.harness import run_investigation
from app.providers import MockProvider
from app.scenarios import load_scenario


class FakeMessages:
    def __init__(self):
        self.calls = []
        self.count = 100
        self.stop_reason = "end_turn"
        self.evidence_id = "E2"
        self.state = "UNKNOWN"

    def count_tokens(self, **kwargs):
        self.calls.append(("count", kwargs))
        return SimpleNamespace(input_tokens=self.count)

    def parse(self, **kwargs):
        self.calls.append(("parse", kwargs))
        return SimpleNamespace(
            stop_reason=self.stop_reason, model="test-resolved-model",
            parsed_output=Diagnosis(
                state=self.state, cause="insufficient_evidence", confirmed=False,
                evidence_ids=[self.evidence_id], next_step="request_authoritative_status",
            ),
            usage=SimpleNamespace(input_tokens=100, output_tokens=30),
        )


def test_claude_swap_keeps_tools_and_normalizes_result(monkeypatch):
    from app import tools

    monkeypatch.setenv("SENTINEL_ALLOW_LIVE", "1")
    incident, _ = load_scenario("UPI-001")
    tool_calls = []
    for name in ("get_ledger_entries", "get_transaction_status", "get_logs"):
        original = getattr(tools, name)

        def read(item, name=name, original=original):
            tool_calls.append(name)
            return original(item)

        monkeypatch.setattr(tools, name, read)

    baseline = run_investigation(incident, MockProvider())
    baseline_calls = tool_calls.copy()
    tool_calls.clear()
    messages = FakeMessages()
    provider = ClaudeProvider("test-model", client=SimpleNamespace(messages=messages))
    report = run_investigation(incident, provider)

    assert isinstance(baseline, Report) and isinstance(report, Report)
    assert baseline.diagnosis.state == report.diagnosis.state == TransactionState.UNKNOWN
    assert tool_calls == baseline_calls == ["get_ledger_entries", "get_transaction_status", "get_logs"]
    assert [call[0] for call in messages.calls] == ["count", "parse"]
    assert messages.calls[0][1]["messages"] == messages.calls[1][1]["messages"]
    assert "UPI-001" not in messages.calls[1][1]["messages"][0]["content"]
    assert report.diagnosis.evidence_ids == ["UPI-001-E2"]


@pytest.mark.parametrize("failure", ["over_budget", "missing_count", "refusal", "bad_evidence", "false_success"])
def test_claude_failures_escalate(monkeypatch, failure):
    monkeypatch.setenv("SENTINEL_ALLOW_LIVE", "1")
    incident, _ = load_scenario("UPI-001")
    messages = FakeMessages()
    if failure == "over_budget":
        messages.count = 8192
    elif failure == "missing_count":
        messages.count = None
    elif failure == "refusal":
        messages.stop_reason = "refusal"
    elif failure == "bad_evidence":
        messages.evidence_id = "unknown-id"
    else:
        messages.state = "SUCCESS"
    report = run_investigation(incident, ClaudeProvider("test-model", client=SimpleNamespace(messages=messages)))
    assert isinstance(report, PartialReport)
    assert report.diagnosis is None
    if failure in {"over_budget", "missing_count"}:
        assert [call[0] for call in messages.calls] == ["count"]


def test_claude_requires_live_opt_in_and_unchanged_fixture(monkeypatch):
    incident, _ = load_scenario("UPI-001")
    messages = FakeMessages()
    provider = ClaudeProvider("test-model", client=SimpleNamespace(messages=messages))
    monkeypatch.delenv("SENTINEL_ALLOW_LIVE", raising=False)
    with pytest.raises(RuntimeError, match="requires"):
        provider.generate(incident)
    monkeypatch.setenv("SENTINEL_ALLOW_LIVE", "1")
    incident.evidence[0].detail = "changed"
    with pytest.raises(ValueError, match="unchanged synthetic"):
        provider.generate(incident)
    assert messages.calls == []


def test_claude_normalizes_usage(monkeypatch):
    monkeypatch.setenv("SENTINEL_ALLOW_LIVE", "1")
    incident, _ = load_scenario("UPI-001")
    provider = ClaudeProvider("test-model", client=SimpleNamespace(messages=FakeMessages()))

    result = provider.generate(incident)

    assert result.input_tokens == 100
    assert result.output_tokens == 30
    assert result.resolved_model_id == "test-resolved-model"
