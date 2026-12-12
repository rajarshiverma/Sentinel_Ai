from app import harness
from app.domain import PartialReport, Report, TransactionState
from app.providers import MockProvider
from app.scenarios import all_scenarios, load_scenario

class SpyProvider:
    def __init__(self):
        self.called = False

    def generate(self, _):
        self.called = True

def test_harness_reads_tools_before_provider(monkeypatch):
    incident, _ = load_scenario("UPI-001")
    calls = []
    for name in ("get_ledger_entries", "get_transaction_status", "get_logs"):
        original = getattr(harness.tools, name)

        def read(item, name=name, original=original):
            calls.append(name)
            return original(item)

        monkeypatch.setattr(harness.tools, name, read)

    class RecordingProvider:
        def generate(self, item):
            calls.append("provider")
            assert [e.id for e in item.evidence] == [e.id for e in incident.evidence]
            return MockProvider().generate(item)


    report = harness.run_investigation(incident, RecordingProvider())
    assert isinstance(report, Report)
    assert report.diagnosis.state == TransactionState.UNKNOWN
    assert calls == ["get_ledger_entries", "get_transaction_status", "get_logs", "provider"]


def test_tool_timeout_escalates_without_calling_provider(monkeypatch):
    incident, _ = load_scenario("UPI-001")

    def timeout(_):
        raise TimeoutError("switch tool timed out")

    monkeypatch.setattr(harness.tools, "get_transaction_status", timeout)

    class ProviderMustNotRun:
        def generate(self, _):
            raise AssertionError("provider called after missing evidence")

    report = harness.run_investigation(incident, ProviderMustNotRun())
    assert isinstance(report, PartialReport)
    assert report.failure_kind == "timeout"
    assert report.diagnosis is None
    assert report.escalation == "manual_investigation"


def test_missing_tool_evidence_escalates(monkeypatch):
    incident, _ = load_scenario("UPI-001")
    monkeypatch.setattr(harness.tools, "get_transaction_status", lambda _: [])
    report = harness.run_investigation(incident, MockProvider())
    assert isinstance(report, PartialReport)
    assert report.diagnosis is None


def test_harness_preserves_mock_baseline():
    for incident, expected in all_scenarios():
        report = harness.run_investigation(incident, MockProvider())
        assert isinstance(report, Report)
        assert report.diagnosis.state == expected["state"]
        assert report.diagnosis.cause == expected["cause"]

def test_wrong_log_source_skips_provider(monkeypatch):
    incident, _ = load_scenario("UPI-001")
    log = harness.tools.get_logs(incident)[0]
    wrong_log = {**log, "source": "switch"}
    monkeypatch.setattr(harness.tools, "get_logs", lambda _: [wrong_log])
    spy = SpyProvider()
    report = harness.run_investigation(incident, spy)
    assert isinstance(report, PartialReport)
    assert spy.called is False
