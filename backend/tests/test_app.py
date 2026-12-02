import logging

import pytest
from fastapi.testclient import TestClient

from app import main
from app.db import client as db_client


@pytest.fixture
def client():
    return TestClient(main.app, raise_server_exceptions=False)


class _OkQuery:
    def __getattr__(self, name):
        return lambda *a, **k: self


class _OkSupabase:
    def table(self, name):
        return _OkQuery()


class _DownSupabase:
    def table(self, name):
        raise ConnectionError("db unreachable")


def test_health_connected(client, monkeypatch):
    monkeypatch.setattr(db_client, "get_supabase", lambda: _OkSupabase())
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["database"] == "connected"
    assert r.json()["squad_mode"] == "mock"


def test_health_degraded_returns_503(client, monkeypatch):
    monkeypatch.setattr(db_client, "get_supabase", lambda: _DownSupabase())
    r = client.get("/api/health")
    assert r.status_code == 503
    assert r.json()["status"] == "degraded"


def test_unhandled_error_hides_message_and_returns_error_id(client, caplog):
    secret = "Jane Doe 0123456789"

    @main.app.get("/_boom")
    def boom():
        raise ValueError(secret)

    with caplog.at_level(logging.INFO):
        r = client.get("/_boom")
    assert r.status_code == 500
    body = r.json()
    assert body["detail"] == "Internal server error"
    assert body["error_id"]
    assert secret not in r.text
    assert secret not in caplog.text
    assert body["error_id"] in caplog.text


def test_cors_allows_configured_origin_only(client):
    ok = client.options(
        "/api/health",
        headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "GET"},
    )
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:3000"
    bad = client.options(
        "/api/health",
        headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"},
    )
    assert "access-control-allow-origin" not in bad.headers
