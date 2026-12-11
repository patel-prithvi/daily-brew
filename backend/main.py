"""FastAPI application entry point for the Daily Brew API."""

import os

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.routes.analytics import router as analytics_router
from backend.routes.chat import router as chat_router
from backend.routes.orders import router as orders_router
from backend.routes.support import router as support_router
from backend.routes.tickets import router as tickets_router

load_dotenv()

frontend_url = os.getenv("FRONTEND_URL", "http://localhost:5173")
allowed_origins = [origin.strip() for origin in frontend_url.split(",") if origin.strip()]

app = FastAPI(title="Daily Brew API")

app.include_router(analytics_router)
app.include_router(chat_router)
app.include_router(orders_router)
app.include_router(tickets_router)
app.include_router(support_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check() -> dict[str, str]:
    """Return service health status."""
    return {
        "status": "ok",
        "service": "daily-brew-api",
    }
