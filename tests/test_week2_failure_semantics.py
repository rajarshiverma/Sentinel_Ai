from app import harness
from app.domain import Report, TransactionState
from app.providers import MockProvider
from app.scenarios import load_scenario


def test_available_switch_evidence_does_not_trigger_tool_retry(monkeypatch):
    incident, _ = load_scenario("UPI-001")
    original_read = harness.tools.get_transaction_status
    calls = {"switch": 0, "provider": 0}

    def read_switch(item):
        calls["switch"] += 1
        return original_read(item)

    class RecordingProvider:
        def generate(self, item):
            calls["provider"] += 1
            return MockProvider().generate(item)

    monkeypatch.setattr(harness.tools, "get_transaction_status", read_switch)
    report = harness.run_investigation(incident, RecordingProvider())

    assert isinstance(report, Report)
    assert report.diagnosis.state == TransactionState.UNKNOWN
    assert calls == {"switch": 1, "provider": 1}
