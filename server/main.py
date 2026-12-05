"""Velvet Protocol — FastAPI backend."""

import sys
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

# Ensure imports work whether launched from repo root or inside server/.
SERVER_DIR = Path(__file__).resolve().parent
if str(SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(SERVER_DIR))

from config import settings

app = FastAPI(
    title="Velvet Protocol — Server",
    description="Backend for the Nocturne Heist game engine.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health(request: Request) -> dict[str, str | int]:
    """Basic health probe verifying active listener port and .env config."""
    return {
        "status": "alive",
        "warden": "C.O.R.V.U.S.",
        "model_mode": settings.model_mode,
        "port": request.url.port or settings.server_port,
        "configured_port": settings.server_port,
    }