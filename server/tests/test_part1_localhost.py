"""Part 1 verification tests for config loading, CORS origins, and /health."""

from fastapi.testclient import TestClient

from config import load_settings, settings
from main import app

client = TestClient(app)


def test_env_settings_loaded(monkeypatch):
    """Confirm default and overridden env settings load cleanly regardless of local .env."""
    monkeypatch.delenv("SERVER_PORT", raising=False)
    monkeypatch.delenv("MODEL_MODE", raising=False)
    default_cfg = load_settings()
    assert default_cfg.model_mode == "local"
    assert default_cfg.server_port == 8000

    monkeypatch.setenv("SERVER_PORT", "8001")
    custom_cfg = load_settings()
    assert custom_cfg.server_port == 8001
    assert "http://localhost:3000" in settings.allowed_origins
    assert "http://127.0.0.1:3000" in settings.allowed_origins


def test_health_endpoint_repeatedly():
    """Confirm /health returns valid JSON matching active settings across repeated hits."""
    for _ in range(5):
        response = client.get("/health")
        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] == "alive"
        assert payload["warden"] == "C.O.R.V.U.S."
        assert payload["configured_port"] == settings.server_port
        assert payload["port"] == settings.server_port


def test_cors_allows_localhost_and_loopback():
    """Confirm browser preflight headers allow both localhost and 127.0.0.1."""
    for origin in ("http://localhost:3000", "http://127.0.0.1:3000"):
        response = client.options(
            "/health",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "GET",
            },
        )
        assert response.status_code == 200
        assert response.headers.get("access-control-allow-origin") == origin
