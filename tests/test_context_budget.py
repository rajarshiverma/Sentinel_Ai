import pytest

from app.context_budget import check_prompt_budget, fits_context
from app.domain import PartialReport
from app.harness import run_investigation
from app.providers import GeminiProvider, LAB_CONTEXT_LIMIT, OUTPUT_RESERVE, CONTEXT_MARGIN
from app.scenarios import load_scenario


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
