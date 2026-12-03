import json
import pandas as pd
import pytest
from app.services import pipeline


def test_adapter_maps_request_to_existing_v4_and_reads_real_artifact(tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline, "ROOT", tmp_path)
    (tmp_path / "run_config.json").write_text((pipeline.Path(__file__).resolve().parents[2] / "run_config.json").read_text(encoding="utf-8"), encoding="utf-8")
    captured = {}

    def fake_run(cfg, args):
        captured.update(cfg=cfg, args=args)
        location = pipeline.paths(cfg)["run"]
        location.mkdir(parents=True, exist_ok=True)
        (location / "final_results_test.json").write_text(json.dumps([{"keyword": "glass skin", "ml_predicted_direction": "STABLE"}]), encoding="utf-8")

    monkeypatch.setattr(pipeline, "run", fake_run)
    output = pipeline.execute_forecast("Beauty", ["glass skin"], 120, 14, 3, 42)
    assert output[0]["keyword"] == "glass skin"
    assert captured["cfg"]["industry"] == "beauty"
    assert captured["cfg"]["window"]["analysis_days"] == 120
    assert captured["cfg"]["window"]["test_days"] == 14
    assert captured["cfg"]["forecast"]["horizon_days"] == 3
    assert captured["args"].no_persist is True


@pytest.mark.parametrize("values, expected", [
    ([1, 1, 1, 1, 1, 1, 1, 2, 3], "EMERGING"),
    ([1, 1, 1, 1, 1, 1, 20, 40, 60], "GROWTH"),
    ([20, 30, 40, 70, 70, 70, 70, 70, 70], "PEAK"),
    ([90, 90, 80, 70, 60, 50, 40, 30, 20], "DECLINE"),
])
def test_lifecycle_stage_comes_from_observed_history(values, expected):
    series = pd.DataFrame({
        "date": pd.date_range("2025-01-05", periods=len(values), freq="7D"),
        "interest": values,
    })
    phase, _ = pipeline._lifecycle_from_history(series, pd)
    assert phase == expected
