import pytest

from app.context_budget import fits_context


def test_mandatory_content_and_output_fit_at_limit():
    assert fits_context(limit=100, instructions=20, evidence=50, output_reserve=30)


def test_oversized_mandatory_evidence_does_not_fit():
    assert not fits_context(limit=100, instructions=20, evidence=51, output_reserve=30)


def test_negative_token_count_is_rejected():
    with pytest.raises(ValueError, match="non-negative"):
        fits_context(limit=100, instructions=20, evidence=-1, output_reserve=30)
