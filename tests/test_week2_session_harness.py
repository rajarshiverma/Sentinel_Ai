from app import harness
from app.domain import PartialReport, Report
from app.providers import MockProvider
from app.scenarios import load_scenario
import pytest

from app.session_log import compact_session, read_events, replay_session, replay_tool_result


def test_harness_records_read_attempts(tmp_path):
    incident, _ = load_scenario("UPI-001")
    path = tmp_path / "session.jsonl"

    report = harness.run_investigation(incident, MockProvider(), session_path=path)
    events = [event for event in read_events(path) if event["type"].startswith("tool_")]

    assert isinstance(report, Report)
    assert [(event["type"], event["source"]) for event in events] == [
        ("tool_started", "ledger"), ("tool_finished", "ledger"),
        ("tool_started", "switch"), ("tool_finished", "switch"),
        ("tool_started", "log"), ("tool_finished", "log"),
    ]
    assert len({event["session_id"] for event in events}) == 1
    assert len({event["attempt_id"] for event in events}) == 3
    for event in events:
        if event["type"] == "tool_finished":
            assert all(record["source"] == event["source"] for record in event["records"])
        else:
            assert "records" not in event

    switch = next(event for event in events if event["type"] == "tool_finished" and event["source"] == "switch")
    replayed = replay_tool_result(read_events(path), switch["attempt_id"])
    assert [item.id for item in replayed] == [item.id for item in incident.evidence if item.source == "switch"]


def test_harness_records_failed_read(tmp_path, monkeypatch):
    incident, _ = load_scenario("UPI-001")
    path = tmp_path / "session.jsonl"

    def timeout(_):
        raise TimeoutError("switch lookup timed out")

    monkeypatch.setattr(harness.tools, "get_transaction_status", timeout)
    report = harness.run_investigation(incident, MockProvider(), session_path=path)

    assert isinstance(report, PartialReport)
    assert report.failure_kind == "timeout"
    events = [event for event in read_events(path) if event["type"] != "runbook_selected"]
    assert [(event["type"], event["source"]) for event in events] == [
        ("tool_started", "ledger"), ("tool_finished", "ledger"),
        ("tool_started", "switch"), ("tool_failed", "switch"),
    ]
    assert events[-1]["failure_stage"] == "read"
    with pytest.raises(ValueError, match="no recorded result"):
        replay_tool_result(read_events(path), events[-1]["attempt_id"])


def test_invalid_tool_evidence_has_no_finished_result(tmp_path, monkeypatch):
    incident, _ = load_scenario("UPI-001")
    path = tmp_path / "session.jsonl"
    original = harness.tools.get_logs(incident)[0]
    monkeypatch.setattr(harness.tools, "get_logs", lambda _: [{**original, "source": "switch"}])

    report = harness.run_investigation(incident, MockProvider(), session_path=path)
    events = list(read_events(path))

    assert isinstance(report, PartialReport)
    assert events[-1]["type"] == "tool_failed"
    assert events[-1]["source"] == "log"
    assert events[-1]["failure_stage"] == "validation"
    assert "records" not in events[-1]


def test_event_write_failure_stops_investigation(tmp_path, monkeypatch):
    incident, _ = load_scenario("UPI-001")
    path = tmp_path / "session.jsonl"
    original_append = harness.append_event

    def storage_failure(path, event):
        if event["type"] != "tool_finished":
            return original_append(path, event)
        raise OSError("disk unavailable")

    monkeypatch.setattr(harness, "append_event", storage_failure)
    report = harness.run_investigation(incident, MockProvider(), session_path=path)
    events = list(read_events(path))

    assert isinstance(report, PartialReport)
    assert events[-1]["type"] == "tool_started"
    assert report.diagnosis is None


def test_initial_report_write_failure_returns_partial(tmp_path, monkeypatch):
    incident, _ = load_scenario("UPI-001")
    path = tmp_path / "session.jsonl"
    original_append = harness.append_event

    def fail_report_write(path, event):
        if event["type"] == "initial_report":
            raise OSError("disk unavailable")
        return original_append(path, event)

    monkeypatch.setattr(harness, "append_event", fail_report_write)
    report = harness.run_investigation(incident, MockProvider(), session_path=path)

    assert isinstance(report, PartialReport)
    assert report.diagnosis is None
    assert not replay_session(read_events(path))["reports"]


def test_compaction_preserves_unknown_and_evidence_references(tmp_path):
    incident, _ = load_scenario("UPI-001")
    path = tmp_path / "session.jsonl"
    report = harness.run_investigation(incident, MockProvider(), session_path=path)

    summary = compact_session(read_events(path), report)

    assert summary["transaction_states"][incident.transaction_id] == "UNKNOWN"
    assert summary["uncertainty"] == report.uncertainty
    assert [item["id"] for item in summary["evidence"]] == report.evidence_ids
    assert {item["source"] for item in summary["evidence"]} == {"ledger", "switch", "log"}


def test_compaction_rejects_missing_evidence(tmp_path):
    incident, _ = load_scenario("UPI-001")
    path = tmp_path / "session.jsonl"
    report = harness.run_investigation(incident, MockProvider(), session_path=path)
    events = [event for event in read_events(path) if event.get("source") != "switch"]

    with pytest.raises(ValueError, match="missing evidence"):
        compact_session(events, report)


def test_replay_reconstructs_recorded_attempts_without_running_tools(tmp_path, monkeypatch):
    incident, _ = load_scenario("UPI-001")
    path = tmp_path / "session.jsonl"
    harness.run_investigation(incident, MockProvider(), session_path=path)
    events = list(read_events(path))
    interrupted = events[:4]  # runbook, completed ledger, started switch

    def must_not_run(_):
        pytest.fail("replay must not call tools")

    monkeypatch.setattr(harness.tools, "get_transaction_status", must_not_run)
    replayed = replay_session(interrupted)
    attempts = list(replayed["attempts"].values())

    assert replayed["incident_id"] == incident.id
    assert replayed["runbook"]["version"] == "1"
    assert [(item["source"], item["status"]) for item in attempts] == [
        ("ledger", "finished"), ("switch", "started"),
    ]
    assert [item["id"] for item in attempts[0]["records"]] == ["UPI-001-E1"]
    assert "records" not in attempts[1]


def test_replay_rejects_mixed_sessions_and_duplicate_finishes(tmp_path):
    incident, _ = load_scenario("UPI-001")
    path = tmp_path / "session.jsonl"
    harness.run_investigation(incident, MockProvider(), session_path=path)
    events = list(read_events(path))
    finished = next(event for event in events if event["type"] == "tool_finished")

    with pytest.raises(ValueError, match="different sessions"):
        replay_session(events + [{**finished, "session_id": "other"}])
    with pytest.raises(ValueError, match="order or source"):
        replay_session(events + [finished])
