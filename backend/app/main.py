"""FastAPI application entrypoint."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import settings
from .db import init_db
from .routers import archive, fetch, generate, meta


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Weekly Arxiv Summary", version="0.1.0", lifespan=lifespan)

# Vite dev server runs on 5173; allow it during local development.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(meta.router)
app.include_router(fetch.router)
app.include_router(generate.router)
app.include_router(archive.router)


@app.get("/api/health")
async def health() -> dict:
    return {"status": "ok"}


# Single-service / hosted mode: serve the built frontend at "/". Mounted last so
# all /api routes above take precedence. html=True serves index.html at "/".
if settings.static_dir and Path(settings.static_dir).is_dir():
    app.mount("/", StaticFiles(directory=settings.static_dir, html=True), name="spa")
