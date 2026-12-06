import json

import pytest

from app import runbooks
from app.domain import PartialReport, Report, TransactionState
from app.harness import run_investigation
from app.providers import MockProvider
from app.runbooks import load_runbook
from app.scenarios import load_scenario
from app.session_log import read_events


def test_explicit_versions_return_distinct_guidance():
    first = load_runbook("upi-timeout", "1")
    second = load_runbook("upi-timeout", "2")

    assert first["version"] == "1"
    assert second["version"] == "2"
    assert len(second["steps"]) > len(first["steps"])
    assert "UNKNOWN" in first["steps"][1]
    assert "UNKNOWN" in second["steps"][1]


def test_missing_version_is_not_replaced_with_latest():
    with pytest.raises(ValueError, match="exist exactly once"):
        load_runbook("upi-timeout", "missing-version")


def test_investigation_pins_runbook_snapshot_before_changes(tmp_path, monkeypatch):
    path = tmp_path / "runbooks.json"
    selected = {"id": "upi-timeout", "version": "1", "steps": ["Keep outcome UNKNOWN."]}
    path.write_text(json.dumps([selected]), encoding="utf-8")
    monkeypatch.setattr(runbooks, "RUNBOOKS", path)
    incident, _ = load_scenario("UPI-001")
    session = tmp_path / "session.jsonl"

    class ChangeRunbookProvider:
        def generate(self, item):
            path.write_text(json.dumps([{**selected, "steps": ["Declare SUCCESS."]}]), encoding="utf-8")
            return MockProvider().generate(item)

    report = run_investigation(incident, ChangeRunbookProvider(), session_path=session)
    event = next(event for event in read_events(session) if event["type"] == "runbook_selected")

    assert isinstance(report, Report)
    assert report.runbook.version == "1"
    assert report.runbook.steps == ("Keep outcome UNKNOWN.",)
    assert event["runbook"] == selected
    assert report.diagnosis.state == TransactionState.UNKNOWN


def test_missing_runbook_version_skips_provider():
    incident, _ = load_scenario("UPI-001")

    class ProviderMustNotRun:
        called = False

        def generate(self, item):
            self.called = True
            raise AssertionError("provider must not be called")

    provider = ProviderMustNotRun()
    report = run_investigation(incident, provider, runbook_version="missing")

    assert isinstance(report, PartialReport)
    assert report.diagnosis is None
    assert report.runbook is None
    assert not provider.called


def test_selected_version_is_in_report():
    incident, _ = load_scenario("UPI-001")
    report = run_investigation(incident, MockProvider(), runbook_version="2")
    assert isinstance(report, Report)
    assert report.runbook.version == "2"


def test_version_three_is_recorded_in_report():
    incident, _ = load_scenario("UPI-001")
    report = run_investigation(incident, MockProvider(), runbook_version="3")
    assert isinstance(report, Report)
    assert report.runbook.version == "3"
    assert report.diagnosis.state == TransactionState.UNKNOWN


def test_tool_failure_preserves_selected_runbook(monkeypatch):
    from app import tools

    incident, _ = load_scenario("UPI-001")

    def timeout(_):
        raise TimeoutError("switch unavailable")

    monkeypatch.setattr(tools, "get_transaction_status", timeout)
    report = run_investigation(incident, MockProvider(), runbook_version="2")

    assert isinstance(report, PartialReport)
    assert report.failure_kind == "timeout"
    assert report.runbook.version == "2"
