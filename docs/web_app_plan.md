# TrendSense web application implementation plan

## Existing system findings

- `main.py` delegates the active v4 workflow to `cli_v4.py`.
- `cli_v4.run(cfg, args)` invokes `forecast_experiment.infer`, the Scout and analysis agents, decision/explainability, then writes a per-run `final_results_*.json` list. Missing compatible prepared artifacts invoke the existing preparation flow.
- Runtime settings live in `run_config.json` and are validated by `runtime_config.py`; the database should be the source of truth for web-owned users, keywords, runs, result snapshots, evidence and reports. Pipeline artifacts remain selection/experiment isolated under a unique per-run root.
- Historical observations are saved as selection-specific CSVs; forecast histories are JSONL; detailed run outputs are JSON. Semantic evidence, source credentials and online history can be unavailable, and must remain explicit in results.
- There is no existing API, auth system, database, or frontend. The current project is a CLI research prototype.

## Proposed structure

```text
backend/app/                 FastAPI routes, auth, SQLAlchemy models, schemas and pipeline worker
backend/alembic/             MySQL migrations
backend/tests/               API, auth, ownership, persistence and worker tests
frontend/                    React + Vite JavaScript client and dashboard
docs/web_app_plan.md         Integration plan and known limits
```

## Implementation sequence

1. Add MySQL-only SQLAlchemy models and an Alembic initial migration.
2. Add hashed-password bearer authentication, user-scoped APIs, keyword CRUD, run queue/status/results, dashboard and authorized CSV/JSON downloads.
3. Integrate the existing v4 pipeline through a managed local background executor with a per-run config/artifact directory; persist actual pipeline output and evidence.
4. Add the Vite React client for registration/login, dashboard, keyword management, run configuration/history, results and downloads.
5. Add tests, Windows PowerShell setup, environment template and API/limitations documentation.

## Limitations to surface

- The initial local worker is process-local and intended for one FastAPI process; multi-worker deployment requires a shared job queue.
- Pipeline runs may require Google Trends access and optional YouTube, NewsAPI and Hugging Face services. Missing sources remain visible and do not create synthetic forecasts.
- The source pipeline currently exposes final per-keyword results and evidence rather than fine-grained stage callbacks, so run progress is `queued`, `running`, and terminal status.
```
