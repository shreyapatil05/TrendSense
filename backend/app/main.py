from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from app.api.routes import router
from app.core.config import settings

app = FastAPI(title="TrendSense API", version="1.0.0", description="MySQL-backed API for the existing TrendSense v4 forecasting pipeline.")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=False, allow_methods=["GET", "POST", "PATCH", "DELETE"], allow_headers=["Authorization", "Content-Type"])
app.include_router(router)


@app.get("/", include_in_schema=False)
def api_home():
    return RedirectResponse(url="/docs")
