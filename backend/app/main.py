from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from loguru import logger

from app.bootstrap import seed_if_empty
from app.config import get_settings
from app.db import db
from app.jobs.scheduler import shutdown_scheduler, start_scheduler
from app.models.orm import create_tables
from app.routers import api_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    Path("logs").mkdir(exist_ok=True)
    Path("data").mkdir(exist_ok=True)
    Path("backups").mkdir(exist_ok=True)
    logger.add("logs/deck.log", rotation="10 MB", retention="14 days")

    if db.is_closed():
        db.connect(reuse_if_open=True)
    create_tables()
    seed_if_empty()

    start_scheduler()
    yield
    shutdown_scheduler()
    if not db.is_closed():
        db.close()


app = FastAPI(title="Deck API", version="2.0.0", lifespan=lifespan)
s = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=s.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


static = s.static_dir
if static and Path(static).is_dir():
    dist = Path(static).resolve()
    assets = dist / "assets"
    if assets.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets)), name="assets")

    @app.get("/{full_path:path}")
    async def spa(full_path: str):
        candidate = dist / full_path
        if candidate.is_file():
            return FileResponse(candidate)
        index = dist / "index.html"
        if index.is_file():
            return FileResponse(index)
        return {"detail": "frontend não construído"}
