import csv
import io
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.api.deps import current_user
from app.db.models import User, Keyword, ForecastRun, KeywordForecast, Report
from app.db.session import get_db
from app.schemas.api import RegisterIn, LoginIn, AuthOut, UserOut, KeywordIn, BulkKeywordIn, KeywordOut, RunIn, RunOut, ResultOut, ProfileUpdateIn, PasswordChangeIn
from app.core.security import hash_password, verify_password, create_access_token
from app.services.presentation import plain_result
from app.services.worker import enqueue

router = APIRouter(prefix="/api/v1")


@router.post("/auth/register", response_model=AuthOut, status_code=201)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "An account with that email already exists")
    user = User(name=body.name.strip(), email=email, password_hash=hash_password(body.password), industry=body.industry, role="user")
    db.add(user)
    db.commit()
    db.refresh(user)
    return AuthOut(access_token=create_access_token(user.id, user.token_version), user=user)


@router.post("/auth/login", response_model=AuthOut)
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Email or password is incorrect")
    return AuthOut(access_token=create_access_token(user.id, user.token_version), user=user)


@router.post("/auth/logout")
def logout(user: User = Depends(current_user), db: Session = Depends(get_db)):
    user.token_version += 1
    db.commit()
    return {"ok": True}


@router.get("/auth/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user


@router.patch("/auth/profile", response_model=UserOut)
def update_profile(body: ProfileUpdateIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    user.name = body.name.strip()
    if user.industry != body.industry:
        user.industry = body.industry
        db.query(Keyword).filter(Keyword.user_id == user.id, Keyword.deleted_at.is_(None)).update(
            {Keyword.industry: body.industry}, synchronize_session=False)
    db.commit()
    db.refresh(user)
    return user


@router.post("/auth/change-password")
def change_password(body: PasswordChangeIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not verify_password(body.current_password, user.password_hash):
        raise HTTPException(400, "Current password is incorrect")
    if body.current_password == body.new_password:
        raise HTTPException(422, "Choose a new password that differs from the current one")
    user.password_hash = hash_password(body.new_password)
    user.token_version += 1
    db.commit()
    return {"message": "Password updated. Sign in again with your new password."}


def _clean_keyword(value: str) -> str:
    value = " ".join(value.strip().split())
    if not value:
        raise HTTPException(422, "Keywords cannot be blank")
    return value


@router.get("/keywords", response_model=list[KeywordOut])
def list_keywords(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return db.scalars(select(Keyword).where(Keyword.user_id == user.id, Keyword.deleted_at.is_(None)).order_by(Keyword.created_at.desc())).all()


def _add_keyword(value, user, db):
    value = _clean_keyword(value)
    normalized = value.casefold()
    existing = db.scalar(select(Keyword).where(Keyword.user_id == user.id, Keyword.normalized == normalized))
    if existing:
        if existing.deleted_at:
            raise HTTPException(409, f"'{value}' was deleted previously and cannot be silently re-added")
        raise HTTPException(409, f"'{value}' already exists")
    row = Keyword(user_id=user.id, value=value, normalized=normalized, industry=user.industry)
    db.add(row)
    db.flush()
    return row


@router.post("/keywords", response_model=KeywordOut, status_code=201)
def add_keyword(body: KeywordIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    try:
        row = _add_keyword(body.keyword, user, db)
        db.commit()
        db.refresh(row)
        return row
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Keyword already exists")


@router.post("/keywords/bulk", response_model=list[KeywordOut], status_code=201)
def add_keywords(body: BulkKeywordIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    values = []
    for raw in body.keywords:
        values.extend(raw.splitlines())
    values = [part.strip() for value in values for part in value.split(",") if part.strip()]
    added = []
    try:
        seen = set()
        for value in values:
            clean = _clean_keyword(value)
            if clean.casefold() in seen:
                continue
            seen.add(clean.casefold())
            added.append(_add_keyword(clean, user, db))
        if not added:
            raise HTTPException(422, "Enter at least one keyword")
        db.commit()
        return added
    except Exception:
        db.rollback()
        raise


@router.patch("/keywords/{keyword_id}", response_model=KeywordOut)
def update_keyword(keyword_id: int, body: KeywordIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.scalar(select(Keyword).where(Keyword.id == keyword_id, Keyword.user_id == user.id, Keyword.deleted_at.is_(None)))
    if not row:
        raise HTTPException(404, "Keyword not found")
    value = _clean_keyword(body.keyword)
    duplicate = db.scalar(select(Keyword).where(Keyword.user_id == user.id, Keyword.normalized == value.casefold(), Keyword.id != keyword_id, Keyword.deleted_at.is_(None)))
    if duplicate:
        raise HTTPException(409, "Keyword already exists")
    row.value, row.normalized = value, value.casefold()
    db.commit()
    db.refresh(row)
    return row


@router.patch("/keywords/{keyword_id}/status", response_model=KeywordOut)
def toggle_keyword(keyword_id: int, active: bool, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.scalar(select(Keyword).where(Keyword.id == keyword_id, Keyword.user_id == user.id, Keyword.deleted_at.is_(None)))
    if not row:
        raise HTTPException(404, "Keyword not found")
    row.is_active = active
    db.commit()
    db.refresh(row)
    return row


@router.delete("/keywords/{keyword_id}", status_code=204)
def delete_keyword(keyword_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.scalar(select(Keyword).where(Keyword.id == keyword_id, Keyword.user_id == user.id, Keyword.deleted_at.is_(None)))
    if not row:
        raise HTTPException(404, "Keyword not found")
    from datetime import datetime, timezone
    row.deleted_at = datetime.now(timezone.utc)
    row.is_active = False
    db.commit()
    return Response(status_code=204)


@router.post("/keywords/bulk-delete")
def delete_keywords(keyword_ids: list[int], user: User = Depends(current_user), db: Session = Depends(get_db)):
    from datetime import datetime, timezone
    ids = set(keyword_ids)
    rows = db.scalars(select(Keyword).where(Keyword.id.in_(ids), Keyword.user_id == user.id, Keyword.deleted_at.is_(None))).all()
    if len(rows) != len(ids):
        raise HTTPException(404, "One or more keywords were not found for this account")
    for row in rows:
        row.deleted_at = datetime.now(timezone.utc)
        row.is_active = False
    db.commit()
    return {"deleted": len(rows)}


@router.post("/forecast-runs", response_model=RunOut, status_code=202)
def create_run(body: RunIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if body.test_days >= body.analysis_days:
        raise HTTPException(422, "test_days must be smaller than analysis_days")
    rows = db.scalars(select(Keyword).where(Keyword.user_id == user.id, Keyword.id.in_(set(body.keyword_ids)), Keyword.is_active.is_(True), Keyword.deleted_at.is_(None))).all()
    if len(rows) != len(set(body.keyword_ids)):
        raise HTTPException(404, "One or more selected keywords are missing, inactive, or not yours")
    run = ForecastRun(user_id=user.id, industry=user.industry, status="queued", analysis_days=body.analysis_days,
                      test_days=body.test_days, horizon_days=body.horizon_days,
                      keyword_snapshot=[row.value for row in sorted(rows, key=lambda item: item.id)])
    db.add(run)
    db.commit()
    db.refresh(run)
    enqueue(run.id)
    return run


@router.get("/forecast-runs", response_model=list[RunOut])
def runs(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return db.scalars(select(ForecastRun).where(ForecastRun.user_id == user.id).order_by(ForecastRun.created_at.desc())).all()


def _owned_run(run_id, user, db):
    run = db.scalar(select(ForecastRun).where(ForecastRun.id == run_id, ForecastRun.user_id == user.id))
    if not run:
        raise HTTPException(404, "Forecast run not found")
    return run


@router.get("/forecast-runs/{run_id}", response_model=RunOut)
def run_detail(run_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return _owned_run(run_id, user, db)


@router.get("/forecast-runs/{run_id}/status")
def run_status(run_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    run = _owned_run(run_id, user, db)
    return {"id": run.id, "status": run.status, "error": run.error_message, "started_at": run.started_at, "completed_at": run.completed_at}


@router.get("/forecast-runs/{run_id}/results", response_model=list[ResultOut])
def run_results(run_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    _owned_run(run_id, user, db)
    return db.scalars(select(KeywordForecast).where(KeywordForecast.run_id == run_id).order_by(KeywordForecast.id)).all()


@router.get("/forecasts/{forecast_id}", response_model=ResultOut)
def forecast_detail(forecast_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.scalar(select(KeywordForecast).join(ForecastRun).where(KeywordForecast.id == forecast_id, ForecastRun.user_id == user.id))
    if not row:
        raise HTTPException(404, "Forecast not found")
    return row


@router.get("/dashboard/summary")
def dashboard(user: User = Depends(current_user), db: Session = Depends(get_db)):
    keyword_count = db.scalar(select(func.count()).select_from(Keyword).where(Keyword.user_id == user.id, Keyword.is_active.is_(True), Keyword.deleted_at.is_(None))) or 0
    all_runs = db.scalars(select(ForecastRun).where(ForecastRun.user_id == user.id).order_by(ForecastRun.created_at.desc()).limit(8)).all()
    latest = all_runs[0] if all_runs else None
    results = db.scalars(select(KeywordForecast).join(ForecastRun).where(ForecastRun.user_id == user.id, ForecastRun.id == latest.id)).all() if latest else []
    return {"industry": user.industry, "keyword_count": keyword_count, "rising": sum(x.direction == "UP" for x in results),
            "stable": sum(x.direction == "STABLE" for x in results), "declining": sum(x.direction == "DOWN" for x in results),
            "unavailable": sum(x.direction == "UNAVAILABLE" for x in results), "recent_runs": all_runs,
            "latest_results": [x.result for x in results],
            "plain_results": [plain_result(x.result or {}) for x in results]}


@router.get("/dashboard/trends")
def dashboard_trends(user: User = Depends(current_user), db: Session = Depends(get_db)):
    latest = db.scalar(select(ForecastRun).where(ForecastRun.user_id == user.id).order_by(ForecastRun.created_at.desc()))
    if not latest:
        return {"run_id": None, "industry": user.industry, "series": []}
    results = db.scalars(select(KeywordForecast).where(KeywordForecast.run_id == latest.id).order_by(KeywordForecast.id)).all()
    # Each keyword is returned as its own series; normalized Google Trends batches are not merged.
    return {"run_id": latest.id, "industry": latest.industry,
            "series": [{"keyword": row.keyword, "history": row.historical_values or [], "forecast": row.forecast_values or [],
                        "direction": row.direction} for row in results]}


def _report_rows(run_id, user, db):
    _owned_run(run_id, user, db)
    return db.scalars(select(KeywordForecast).where(KeywordForecast.run_id == run_id).order_by(KeywordForecast.id)).all()


@router.get("/reports")
def reports(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return db.scalars(select(Report).where(Report.user_id == user.id).order_by(Report.created_at.desc())).all()


@router.get("/reports/{report_id}")
def report_detail(report_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    report = db.scalar(select(Report).where(Report.id == report_id, Report.user_id == user.id))
    if not report:
        raise HTTPException(404, "Report not found")
    return report


@router.get("/forecast-runs/{run_id}/reports/{format}")
def download_report(run_id: int, format: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if format not in {"csv", "pdf"}:
        raise HTTPException(404, "Supported formats are csv and pdf")
    rows = _report_rows(run_id, user, db)
    if format == "pdf":
        run = _owned_run(run_id, user, db)
        from app.services.reports import build_pdf
        return Response(build_pdf(run, rows), media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="trendsense-run-{run_id}.pdf"'})
    stream = io.StringIO()
    columns = ["Trend", "Forecast direction", "Decision", "Current lifecycle stage", "Authenticity check", "Decision explanation", "Expected search interest", "Plain-language explanation"]
    writer = csv.DictWriter(stream, fieldnames=columns, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        view = plain_result(row.result or {})
        writer.writerow({
            "Trend": view["keyword"],
            "Forecast direction": view["movement"],
            "Decision": view["decision"],
            "Current lifecycle stage": view["phase"],
            "Authenticity check": view["authenticity"],
            "Decision explanation": view["recommendation_note"],
            "Expected search interest": view["predicted_interest"],
            "Plain-language explanation": view["explanation"],
        })
    return Response(stream.getvalue(), media_type="text/csv", headers={"Content-Disposition": f'attachment; filename="trendsense-run-{run_id}.csv"'})


@router.get("/reports/{report_id}/download")
def download_report_by_id(report_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    report = db.scalar(select(Report).where(Report.id == report_id, Report.user_id == user.id))
    if not report:
        raise HTTPException(404, "Report not found")
    format = "csv" if report.report_type.endswith("csv") else "pdf"
    return download_report(report.run_id, format, user, db)


@router.get("/health")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(select(1))
    except Exception:
        raise HTTPException(503, "MySQL database is unavailable")
    return {"status": "ok", "database": "mysql", "pipeline": "TrendSense v4"}
