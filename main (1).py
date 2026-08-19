"""
FastAPI application entrypoint. Run with:
    uvicorn app.main:app --reload
"""
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.routers import admin, admin_content, auth, leaderboard, shop, skaters, sponsors, team, tournaments

Path("static").mkdir(exist_ok=True)  # StaticFiles needs the directory to exist at mount time

app = FastAPI(
    title="Inline Manager API",
    description="Fantasy sports backend for elite senior inline speed skating.",
    version="0.1.0",
)

# Loosened for local Next.js dev (localhost:3000); tighten to your real
# frontend origin(s) before deploying.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(auth.router)
app.include_router(tournaments.router)
app.include_router(skaters.router)
app.include_router(team.router)
app.include_router(leaderboard.router)
app.include_router(admin.router)
app.include_router(admin_content.router)
app.include_router(shop.router)
app.include_router(sponsors.router)


@app.get("/health", tags=["meta"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}
