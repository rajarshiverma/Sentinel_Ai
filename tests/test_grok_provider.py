from types import SimpleNamespace

import pytest

pytest.importorskip("xai_sdk")

from app.domain import Diagnosis, PartialReport, Report, TransactionState
from app.grok_provider import GrokProvider
from app.harness import run_investigation
from app.providers import MockProvider
from app.scenarios import load_scenario


class FakeClient:
    def __init__(self):
        self.tokenizer = self
        self.chat = self
        self.calls = []
        self.count = 100
        self.finish_reason = "REASON_STOP"
        self.evidence_id = "E2"
        self.state = "UNKNOWN"

    def tokenize_text(self, *, text, model):
        self.calls.append(("count", text, model))
        return [0] * self.count

    def create(self, **kwargs):
        self.calls.append(("create", kwargs))
        return self

    def append(self, message):
        self.calls.append(("append", message.content[0].text))

    def parse(self, shape):
        self.calls.append(("parse", shape))
        diagnosis = Diagnosis(
            state=self.state, cause="insufficient_evidence", confirmed=False,
            evidence_ids=[self.evidence_id], next_step="request_authoritative_status",
        )
        usage = SimpleNamespace(prompt_tokens=100, completion_tokens=30, reasoning_tokens=5, total_tokens=135)
        return SimpleNamespace(finish_reason=self.finish_reason, usage=usage), diagnosis


def test_grok_provider_swap_uses_same_tools(monkeypatch):
    from app import tools

    monkeypatch.setenv("SENTINEL_ALLOW_LIVE", "1")
    incident, _ = load_scenario("UPI-001")
    calls = []
    for name in ("get_ledger_entries", "get_transaction_status", "get_logs"):
        original = getattr(tools, name)

        def read(item, name=name, original=original):
            calls.append(name)
            return original(item)

        monkeypatch.setattr(tools, name, read)
    baseline = run_investigation(incident, MockProvider())
    baseline_calls = calls.copy()
    calls.clear()
    client = FakeClient()
    report = run_investigation(incident, GrokProvider("test-model", client=client))

    assert isinstance(baseline, Report) and isinstance(report, Report)
    assert baseline.diagnosis.state == report.diagnosis.state == TransactionState.UNKNOWN
    assert calls == baseline_calls == ["get_ledger_entries", "get_transaction_status", "get_logs"]
    assert [call[0] for call in client.calls] == ["count", "create", "append", "parse"]
    assert client.calls[0][1] == client.calls[2][1]
    assert client.calls[1][1]["store_messages"] is False
    assert report.diagnosis.evidence_ids == ["UPI-001-E2"]


@pytest.mark.parametrize("failure", ["over_budget", "incomplete", "bad_evidence", "false_success"])
def test_grok_failures_escalate(monkeypatch, failure):
    monkeypatch.setenv("SENTINEL_ALLOW_LIVE", "1")
    incident, _ = load_scenario("UPI-001")
    client = FakeClient()
    if failure == "over_budget":
        client.count = 8192
    elif failure == "incomplete":
        client.finish_reason = "REASON_MAX_LEN"
    elif failure == "bad_evidence":
        client.evidence_id = "unknown-id"
    else:
        client.state = "SUCCESS"
    report = run_investigation(incident, GrokProvider("test-model", client=client))
    assert isinstance(report, PartialReport)
    assert report.diagnosis is None
    if failure == "over_budget":
        assert [call[0] for call in client.calls] == ["count"]


def test_grok_requires_opt_in_and_unchanged_fixture(monkeypatch):
    incident, _ = load_scenario("UPI-001")
    client = FakeClient()
    provider = GrokProvider("test-model", client=client)
    monkeypatch.delenv("SENTINEL_ALLOW_LIVE", raising=False)
    with pytest.raises(RuntimeError, match="requires"):
        provider.generate(incident)
    monkeypatch.setenv("SENTINEL_ALLOW_LIVE", "1")
    incident.evidence[0].detail = "changed"
    with pytest.raises(ValueError, match="unchanged synthetic"):
        provider.generate(incident)
    assert client.calls == []
