from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import logging
from sqlalchemy import select
from app.db.session import SessionLocal
from app.db.models import ForecastRun, KeywordForecast, Evidence, Report, Keyword
from app.services.pipeline import execute_forecast

executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="trendsense-run")
logger = logging.getLogger(__name__)


def enqueue(run_id: int):
    executor.submit(_execute, run_id)


def _execute(run_id: int):
    with SessionLocal() as db:
        run = db.get(ForecastRun, run_id)
        if not run:
            return
        run.status = "running"
        run.started_at = datetime.now(timezone.utc)
        db.commit()
        inputs = (run.industry, list(run.keyword_snapshot), run.analysis_days, run.test_days, run.horizon_days, run.id)
    try:
        records = execute_forecast(*inputs)
        with SessionLocal() as db:
            run = db.get(ForecastRun, run_id)
            decisions = []
            for row in records:
                keyword = db.scalar(select(KeywordForecast).where(KeywordForecast.run_id == run_id, KeywordForecast.keyword == row.get("keyword")))
                if keyword:
                    continue
                value = str(row.get("keyword", ""))
                owned_keyword = db.scalar(select(Keyword).where(Keyword.user_id == run.user_id, Keyword.normalized == value.casefold()))
                forecast = KeywordForecast(run_id=run_id, keyword_id=owned_keyword.id if owned_keyword else None, keyword=value,
                    direction=str(row.get("ml_predicted_direction", "UNAVAILABLE")), decision=row.get("decision"), result=row,
                    historical_values=row.get("historical_series"),
                    forecast_values=([{"date": row.get("target_date"), "value": row.get("predicted_interest")}]
                                     if row.get("predicted_interest") is not None else None),
                    forecast_date=_parse_date(row.get("target_date")), model_name=row.get("numeric_model") or row.get("ml_forecast_method"),
                    metrics=None)
                db.add(forecast)
                db.flush()
                decisions.append(row.get("decision", "WAIT"))
                for ev in row.get("raw_evidence", []) or []:
                    db.add(Evidence(forecast_id=forecast.id, source=ev.get("source"), url=ev.get("url"),
                                    text=ev.get("title") or ev.get("description") or ev.get("summary"),
                                    relevance_score=ev.get("similarity"), published_at=_parse_date(ev.get("published_at")), payload=ev))
            run.overall_decision = _overall(decisions)
            run.status = "completed" if len(records) == len(run.keyword_snapshot) else "partially_completed"
            run.completed_at = datetime.now(timezone.utc)
            db.flush()
            db.add(Report(user_id=run.user_id, run_id=run.id, report_type="results_csv", storage_key=f"run:{run.id}:csv"))
            db.add(Report(user_id=run.user_id, run_id=run.id, report_type="results_pdf", storage_key=f"run:{run.id}:pdf"))
            db.commit()
    except Exception as exc:
        logger.exception("TrendSense pipeline run %s failed", run_id)
        with SessionLocal() as db:
            run = db.get(ForecastRun, run_id)
            if run:
                run.status = "failed"
                run.error_message = f"{type(exc).__name__}; see server logs for details"
                run.completed_at = datetime.now(timezone.utc)
                db.commit()


def _parse_date(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def _overall(decisions):
    if not decisions:
        return "UNAVAILABLE"
    counts = {value: decisions.count(value) for value in set(decisions)}
    return max(counts, key=lambda value: (counts[value], value))
