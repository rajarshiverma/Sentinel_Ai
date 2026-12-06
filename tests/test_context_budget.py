import pytest

from app.context_budget import fits_context
from app.domain import PartialReport, Report
from app.harness import run_with_practice_budget
from app.providers import MockProvider
from app.scenarios import load_scenario


def test_mandatory_content_and_output_fit_at_limit():
    assert fits_context(limit=100, instructions=20, evidence=50, output_reserve=30)


def test_oversized_mandatory_evidence_does_not_fit():
    assert not fits_context(limit=100, instructions=20, evidence=51, output_reserve=30)


def test_negative_token_count_is_rejected():
    with pytest.raises(ValueError, match="non-negative"):
        fits_context(limit=100, instructions=20, evidence=-1, output_reserve=30)


def test_budget_gate_calls_provider_only_when_content_fits():
    incident, _ = load_scenario("UPI-001")

    class SpyProvider:
        def __init__(self):
            self.called = False

        def generate(self, item):
            self.called = True
            return MockProvider().generate(item)

    spy = SpyProvider()
    report = run_with_practice_budget(
        incident, spy, limit=100, instructions=20, evidence=51, output_reserve=30
    )
    assert isinstance(report, PartialReport)
    assert report.diagnosis is None
    assert not spy.called

    report = run_with_practice_budget(
        incident, spy, limit=100, instructions=20, evidence=50, output_reserve=30
    )
    assert isinstance(report, Report)
    assert spy.called
