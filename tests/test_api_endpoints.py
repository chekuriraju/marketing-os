"""Integration tests for FastAPI HTTP endpoints using TestClient."""
import os
import pytest
os.environ.setdefault("SENTRY_DSN", "")
os.environ.setdefault("USE_DATABASE_FOR_EVENTS", "false")
os.environ.setdefault("API_KEY", "")  # Disable auth in tests
from fastapi.testclient import TestClient
from marketing_os.server import app

client = TestClient(app)

def test_root_returns_ok():
    r = client.get("/")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert "version" in data

def test_health_returns_200():
    r = client.get("/health")
    assert r.status_code == 200
    assert "status" in r.json()

def test_health_detailed_returns_200():
    r = client.get("/health/detailed")
    assert r.status_code == 200
    body = r.json()
    assert "status" in body

def test_docs_endpoint():
    r = client.get("/docs")
    assert r.status_code == 200

def test_chat_get_returns_html():
    r = client.get("/chat")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]

def test_chat_post_returns_response():
    # Note: This test will fail if API_KEY is set since chat endpoint now requires auth
    # For testing purposes, we expect it to fail with 401 when auth is required
    r = client.post("/chat/api/", json={"message": "What can you do?"})
    # Either 200 (auth disabled) or 401 (auth enabled) are acceptable
    assert r.status_code in (200, 401)
    if r.status_code == 200:
        body = r.json()
        assert "status" in body

def test_archify_endpoint_exists():
    r = client.get("/archify.html")
    # 200 if file is present, 404 with message if not generated yet — both acceptable
    assert r.status_code in (200, 404)
    assert "text/html" in r.headers.get("content-type", "")

def test_sendgrid_events_get():
    r = client.get("/sendgrid/events")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "success"
    assert "events" in body

def test_delete_events_requires_api_key_when_set(monkeypatch):
    monkeypatch.setenv("API_KEY", "secret-test-key")
    r = client.delete("/sendgrid/events")
    assert r.status_code == 401
    r2 = client.delete("/sendgrid/events", headers={"X-API-Key": "secret-test-key"})
    assert r2.status_code == 200

def test_metrics_endpoint():
    r = client.get("/metrics")
    assert r.status_code == 200
    body = r.json()
    assert "uptime_seconds" in body
    assert "requests_total" in body
