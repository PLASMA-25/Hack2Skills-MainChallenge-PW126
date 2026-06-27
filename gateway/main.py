from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from services.analytics_service.router import router as analytics_router
from services.auth_service.router import router as auth_router
from services.counselor_service.router import router as counselor_router
from services.mood_service.router import router as mood_router
from shared.config import settings
from shared.mcp.bootstrap import init_tools

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_tools()
    logger.info("MCP tools initialized")
    yield


app = FastAPI(title="MindAnchor API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(mood_router)
app.include_router(analytics_router)
app.include_router(counselor_router)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


_dist_candidates = [
    Path(__file__).resolve().parents[1] / "frontend" / "dist",
    Path(__file__).resolve().parents[2] / "frontend" / "dist",
]
dist_path = next((p for p in _dist_candidates if p.is_dir()), _dist_candidates[0])

if dist_path.is_dir():
    logger.info("Serving frontend from %s", dist_path)
    app.mount("/", StaticFiles(directory=str(dist_path), html=True), name="spa")
else:
    logger.warning("Frontend dist not found at %s", dist_path)
