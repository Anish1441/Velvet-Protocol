"""Central configuration loader for Velvet Protocol server."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# Always resolve .env from project root so running from server/ or root both work.
ROOT_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT_DIR / ".env"
load_dotenv(dotenv_path=ENV_PATH)


def _build_allowed_origins(client_url: str) -> list[str]:
    """Allow both localhost and 127.0.0.1 origins to prevent CORS mismatches."""
    origins = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]
    cleaned = client_url.strip().rstrip("/")
    if cleaned:
        origins.append(cleaned)
        if "localhost" in cleaned:
            origins.append(cleaned.replace("localhost", "127.0.0.1"))
        elif "127.0.0.1" in cleaned:
            origins.append(cleaned.replace("127.0.0.1", "localhost"))
    # Keep order while removing duplicates.
    return list(dict.fromkeys(origins))


@dataclass(frozen=True)
class Settings:
    """Shared server, CORS, and AI provider settings read from environment."""

    model_mode: str
    ollama_host: str
    ollama_model: str
    groq_api_key: str
    gemini_api_key: str
    sarvam_api_key: str
    server_port: int
    allowed_origins: list[str]


def load_settings() -> Settings:
    """Read current environment variables into an immutable Settings object."""
    client_url = os.getenv("CLIENT_URL", "http://localhost:3000")
    raw_port = os.getenv("SERVER_PORT", "8000").strip()
    server_port = int(raw_port) if raw_port.isdigit() else 8000
    return Settings(
        model_mode=os.getenv("MODEL_MODE", "local").strip().lower(),
        ollama_host=os.getenv("OLLAMA_HOST", "http://localhost:11434").strip().rstrip("/"),
        ollama_model=os.getenv("OLLAMA_MODEL", "qwen3.5:4b").strip(),
        groq_api_key=os.getenv("GROQ_API_KEY", "").strip(),
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        sarvam_api_key=os.getenv("SARVAM_API_KEY", "").strip(),
        server_port=server_port,
        allowed_origins=_build_allowed_origins(client_url),
    )


settings = load_settings()
