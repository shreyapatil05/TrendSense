# TrendSense frontend

React + Vite single-page client for the FastAPI service in `../backend`. The client only calls HTTP endpoints; it does not connect to MySQL or generate forecast values.

## Windows PowerShell

```powershell
Copy-Item .env.example .env.local
npm install
npm run dev
```

Set `VITE_API_URL` in `.env.local` when the backend is hosted elsewhere. The default is `http://localhost:8000/api/v1`. No credentials belong in frontend environment variables.

## Implemented screens

- Registration and login with industry selection.
- Industry dashboard with saved pipeline results and empty states.
- Keyword add, activation, deactivation and soft deletion.
- Forecast window configuration and asynchronous run submission.
- Run history with authorized PDF reports and plain-language CSV tables.
- Trend checks for expected movement, current stage, available authenticity evidence, and suggested next steps.
- Profile settings for name, industry, and password.
- A dashboard graph that separates past search interest from the forecast outlook.

Forecast outputs are returned by the existing TrendSense v4 backend pipeline. There is no mock-data fallback.
