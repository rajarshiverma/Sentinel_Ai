import pytest

from app.runbooks import load_runbook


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
        load_runbook("upi-timeout", "3")
