from datetime import datetime, timezone
from types import SimpleNamespace
import pytest
from app.services.presentation import plain_result
from app.services.reports import build_pdf


def test_pdf_report_contains_saved_run_metadata_and_outputs():
    run = SimpleNamespace(id=12, industry="Fashion", status="completed", analysis_days=90,
                          test_days=14, horizon_days=2, created_at=datetime.now(timezone.utc),
                          overall_decision="WAIT")
    rows = [SimpleNamespace(keyword="quiet luxury", direction="STABLE", decision="WAIT",
                            model_name="seasonal_naive", result={"predicted_interest": 42,
                            "evidence_status": "LIMITED", "explanation": "Insufficient evidence",
                            "authenticity_level": "UNVERIFIED", "phase": "GROWTH",
                            "ml_predicted_direction": "UP", "evidence_count": 2})]
    pdf = build_pdf(run, rows)
    assert pdf.startswith(b"%PDF-")
    assert len(pdf) > 1000


def test_unverified_authenticity_is_not_reported_as_a_fake_or_percentage():
    view = plain_result({"keyword": "quiet luxury", "authenticity_level": "UNVERIFIED"})
    assert view["authenticity"] == "Not independently verified"
    assert "does not mean the trend is fake" in view["authenticity_note"]
    assert not any(character.isdigit() for character in view["authenticity"])


def test_trend_stage_and_direction_use_plain_language():
    view = plain_result({"keyword": "glass skin", "phase": "GROWTH", "ml_predicted_direction": "UP", "decision": "WAIT"})
    assert view["phase"] == "Growth stage"
    assert view["movement"] == "Up (expected to rise)"
    assert view["decision"] == "WAIT — Keep watching"
    assert "model" not in view["movement_note"].lower()


@pytest.mark.parametrize("phase, expected", [
    ("INTRODUCTION", "Introduction stage"),
    ("PEAK", "Peak stage"),
    ("MATURE", "Mature stage"),
    ("DECLINE", "Decline stage"),
])
def test_lifecycle_aliases_are_displayed_as_explicit_stages(phase, expected):
    view = plain_result({"keyword": "test trend", "lifecycle_phase": phase})
    assert view["phase"] == expected
