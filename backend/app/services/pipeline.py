"""Adapter for the existing configured TrendSense v4 pipeline."""
import json
from pathlib import Path
from types import SimpleNamespace
from dotenv import load_dotenv
from runtime_config import load_config, paths, validate_config

ROOT = Path(__file__).resolve().parents[3]
load_dotenv(ROOT / ".env")
from cli_v4 import run


def _lifecycle_from_history(subset, pd):
    from agents.lifecycle_agent import determine_lifecycle_phase

    weekly = subset.set_index("date")["interest"].resample("W").mean().dropna()
    recent_count = min(3, len(weekly))
    if not recent_count:
        return "UNKNOWN", "No dated search history is available to identify the current stage."
    recent_avg = float(weekly.tail(recent_count).mean())
    previous = weekly.iloc[-(recent_count * 2):-recent_count]
    earlier = weekly.iloc[:-recent_count]
    previous_avg = float(previous.mean()) if len(previous) else None
    historical_avg = float(weekly.mean())
    velocity = recent_avg - historical_avg
    previous_velocity = previous_avg - float(earlier.mean()) if previous_avg is not None and len(earlier) else None
    acceleration = velocity - previous_velocity if previous_velocity is not None else None
    lifecycle_signal = {"details": {"google_trends": {
        "available": True, "observations": len(weekly), "recent_avg": recent_avg,
        "historical_avg": historical_avg, "previous_avg": previous_avg,
        "velocity": velocity, "acceleration": acceleration, "rising": velocity >= 5,
    }}}
    return determine_lifecycle_phase(lifecycle_signal)


def execute_forecast(industry: str, keywords: list[str], analysis_days: int, test_days: int, horizon_days: int, run_id: int):
    cfg = load_config(ROOT / "run_config.json")
    cfg["industry"] = industry.lower()
    cfg["keywords"]["selected"] = list(keywords)
    cfg["window"]["analysis_days"] = analysis_days
    cfg["window"]["test_days"] = test_days
    cfg["forecast"]["horizon_days"] = horizon_days
    cfg["collection"]["history_days"] = max(cfg["collection"]["history_days"], analysis_days)
    cfg["paths"]["root"] = str(ROOT / "data" / "v4" / "web_runs" / str(run_id))
    cfg = validate_config(cfg)
    args = SimpleNamespace(offline=False, input=None, cache=False, no_semantic=False,
                           no_persist=True, replay=False, plots=False, prepare=True,
                           refresh_history=False, retrain=False, legacy_history="data/historical/google_trends_daily.csv")
    run(cfg, args)
    artifact_dir = paths(cfg)["run"]
    outputs = sorted(artifact_dir.glob("final_results_*.json"), key=lambda path: path.stat().st_mtime)
    if not outputs:
        raise RuntimeError("TrendSense pipeline completed without producing its result artifact")
    results = json.loads(outputs[-1].read_text(encoding="utf-8"))
    # The inference contract contains the current point and predicted value; the compatible
    # selection history provides authentic observed points for the persisted explorer.
    history_path = paths(cfg)["history"]
    if history_path.exists():
        import pandas as pd
        history = pd.read_csv(history_path)
        if {"keyword", "date", "interest"}.issubset(history.columns):
            for item in results:
                subset = history[history["keyword"].astype(str).str.casefold() == str(item.get("keyword", "")).casefold()].copy()
                subset["date"] = pd.to_datetime(subset["date"], errors="coerce")
                subset["interest"] = pd.to_numeric(subset["interest"], errors="coerce")
                subset = subset.dropna(subset=["date", "interest"]).sort_values("date")
                item["historical_series"] = [
                    {"date": str(row.date), "value": float(row.interest)}
                    for row in subset.tail(30).itertuples(index=False)
                ]
                # Use the existing TrendSense lifecycle classifier with observed history.
                # The forecast direction is not a lifecycle phase.
                phase, phase_description = _lifecycle_from_history(subset, pd)
                item["phase"] = phase
                item["lifecycle_phase"] = phase
                item["phase_description"] = phase_description
    return results
