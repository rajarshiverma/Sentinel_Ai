import json

import pytest

from app.session_log import append_event, read_events, tool_attempt_status
from app.scenarios import load_scenario
from app.tools import get_transaction_status


def test_events_append_and_replay_in_order(tmp_path):
    path = tmp_path / "session.jsonl"
    started = {"type": "tool_started", "attempt_id": "switch-1"}
    finished = {"type": "tool_finished", "attempt_id": "switch-1"}

    append_event(path, started)
    append_event(path, finished)

    assert list(read_events(path)) == [started, finished]
    assert len(path.read_text(encoding="utf-8").splitlines()) == 2


def test_replay_rejects_interrupted_write(tmp_path):
    path = tmp_path / "session.jsonl"
    path.write_text('{"type": "tool_started"}\n{"type":', encoding="utf-8")

    with pytest.raises(json.JSONDecodeError):
        list(read_events(path))


def test_replay_reconstructs_one_attempt(tmp_path):
    path = tmp_path / "session.jsonl"
    for event in (
        {"type": "tool_started", "attempt_id": "switch-1"},
        {"type": "tool_started", "attempt_id": "ledger-1"},
        {"type": "tool_finished", "attempt_id": "switch-1"},
    ):
        append_event(path, event)

    assert tool_attempt_status(read_events(path), "switch-1") == "finished"
    assert tool_attempt_status(read_events(path), "ledger-1") == "started"


def test_replay_rejects_finish_without_start():
    events = [{"type": "tool_finished", "attempt_id": "switch-1"}]
    with pytest.raises(ValueError, match="invalid event order"):
        tool_attempt_status(events, "switch-1")


def test_replay_cannot_confirm_unrecorded_completion(tmp_path):
    path = tmp_path / "session.jsonl"
    append_event(path, {"type": "tool_started", "attempt_id": "switch-1"})

    incident, _ = load_scenario("UPI-001")
    result = get_transaction_status(incident)
    # Simulate a crash before recording tool_finished.

    assert result
    assert tool_attempt_status(read_events(path), "switch-1") == "started"
