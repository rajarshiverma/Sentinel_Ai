from fastapi.testclient import TestClient

from app import api
from app.session_log import read_events, replay_tool_result


def test_api_saves_session_for_each_investigation(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "SESSION_DIR", tmp_path)
    client = TestClient(api.app)

    for _ in range(2):
        response = client.get("/incidents/UPI-001/report")
        assert response.json()["diagnosis"]["state"] == "UNKNOWN"

    paths = list(tmp_path.glob("*.jsonl"))
    assert len(paths) == 2
    for path in paths:
        events = list(read_events(path))
        switch = next(e for e in events if e["type"] == "tool_finished" and e["source"] == "switch")
        assert [e.id for e in replay_tool_result(read_events(path), switch["attempt_id"])] == ["UPI-001-E2"]


def test_api_escalates_when_session_directory_cannot_be_created(tmp_path, monkeypatch):
    blocked = tmp_path / "not_a_directory"
    blocked.write_text("blocked", encoding="utf-8")
    monkeypatch.setattr(api, "SESSION_DIR", blocked)

    response = TestClient(api.app).get("/incidents/UPI-001/report")

    assert response.json()["report_type"] == "partial_summary"
    assert response.json()["diagnosis"] is None
    assert response.json()["escalation"] == "manual_investigation"
