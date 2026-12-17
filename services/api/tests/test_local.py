"""Contract, security and legacy database compatibility tests for FastAPI local API."""
from __future__ import annotations

import sqlite3
import time
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from services.api.local import create_app

PASSWORD = "Long-Local-Test-Password!2026"


@pytest.fixture
def fixture(tmp_path):
    path = tmp_path / "alerts.sqlite3"
    with TestClient(create_app(password=PASSWORD, database_path=path),
                    base_url="http://127.0.0.1:8767") as client:
        yield client, path


def login(client: TestClient):
    response = client.post("/api/v1/auth/login", json={"password": PASSWORD})
    assert response.status_code == 200
    assert response.json() == {"authenticated": True}
    assert "httponly" in response.headers["set-cookie"].lower()
    assert "samesite=strict" in response.headers["set-cookie"].lower()


def add(client: TestClient, source="simulation"):
    return client.post("/api/v1/alerts", json={
        "event": "doorbell", "score": .92, "source": source
    })


@pytest.mark.parametrize("method,path,body", [
    ("get", "/api/v1/alerts", None),
    ("post", "/api/v1/alerts", {"event": "doorbell", "score": .92, "source": "simulation"}),
    ("delete", "/api/v1/alerts", None),
    ("patch", "/api/v1/alerts/123e4567-e89b-42d3-a456-426614174000/ack", None),
    ("get", "/api/v1/preferences", None),
    ("put", "/api/v1/preferences", {"high_contrast": False, "large_text": False, "vibration": False}),
    ("get", "/api/v1/retention", None),
    ("put", "/api/v1/retention", {"days": 7}),
    ("post", "/api/v1/auth/logout", None),
])
def test_protected_routes_require_login(fixture, method, path, body):
    client, _ = fixture
    response = getattr(client, method)(path, **({"json": body} if body is not None else {}))
    assert response.status_code == 401


def test_status_always_truthful_without_AWS():
    with TestClient(create_app(), base_url="http://127.0.0.1:8767") as client:
        assert client.get("/api/health").json()["mode"] == "architecture_scaffold"
        assert client.get("/api/v1/status").json()["cloud_connected"] is False
        response = client.get("/api/v1/alerts")
        assert response.status_code == 503


def test_auth_login_logout_session_cookie(fixture):
    client, _ = fixture
    assert client.get("/api/v1/auth/status").json() == {"authenticated": False}
    assert client.post("/api/v1/auth/login", json={"password": "wrong"}).status_code == 401
    login(client)
    assert client.get("/api/v1/auth/status").json() == {"authenticated": True}
    assert client.post("/api/v1/auth/logout").json() == {"authenticated": False}
    assert client.get("/api/v1/auth/status").json() == {"authenticated": False}
    assert client.get("/api/v1/alerts").status_code == 401


def test_alert_round_trip_and_explicit_deletion(fixture):
    client, path = fixture
    login(client)
    created = add(client)
    assert created.status_code == 201
    first = created.json()
    assert first["acknowledged"] is False and first["source"] == "simulation"
    records = client.get("/api/v1/alerts").json()["items"]
    assert len(records) == 1 and records[0]["id"] == first["id"]
    ack = client.patch(f"/api/v1/alerts/{first['id']}/ack")
    assert ack.status_code == 200 and ack.json()["acknowledged"] is True
    assert client.delete("/api/v1/alerts").json() == {"deleted": 1}
    assert client.get("/api/v1/alerts").json() == {"items": []}
    with sqlite3.connect(path) as conn:
        columns = {x[1] for x in conn.execute("PRAGMA table_info(alerts)")}
        assert "audio" not in columns and "password" not in columns


def test_preferences_and_retention_persist_with_existing_database(fixture):
    client, path = fixture
    login(client)
    value = {"high_contrast": True, "large_text": False, "vibration": True}
    assert client.put("/api/v1/preferences", json=value).json() == value
    assert client.put("/api/v1/retention", json={"days": 9}).json() == {"days": 9}
    with TestClient(create_app(password=PASSWORD, database_path=path),
                    base_url="http://127.0.0.1:8767") as restarted:
        login(restarted)
        assert restarted.get("/api/v1/preferences").json() == value
        assert restarted.get("/api/v1/retention").json() == {"days": 9}


@pytest.mark.parametrize("value", [None, True, False, -1, 0, 366, 1.2, "30", []])
def test_retention_rejects_bad_values(fixture, value):
    client, _ = fixture
    login(client)
    assert client.put("/api/v1/retention", json={"days": value}).status_code == 400


@pytest.mark.parametrize("payload", [
    {"event": "doorbell", "score": 1.1, "source": "simulation"},
    {"event": "doorbell", "score": True, "source": "simulation"},
    {"event": "unknown", "score": .9, "source": "simulation"},
    {"event": "doorbell", "score": .9, "source": "aws_model"},
    {"event": "doorbell", "score": .9, "source": "simulation", "audio": "secret"},
])
def test_alert_input_validation_retained(fixture, payload):
    client, _ = fixture
    login(client)
    assert client.post("/api/v1/alerts", json=payload).status_code == 400


def test_bad_origin_and_host_blocked(fixture):
    client, _ = fixture
    good = {"password": PASSWORD}
    assert client.post("/api/v1/auth/login", json=good,
                       headers={"Origin": "https://malicious.example"}).status_code == 403
    assert client.post("/api/v1/auth/login", json=good,
                       headers={"Host": "malicious.example"}).status_code == 403
    login(client)
    assert client.delete("/api/v1/alerts",
                         headers={"Origin": "https://malicious.example"}).status_code == 403


def test_login_rate_limit_is_preserved(fixture):
    client, _ = fixture
    for i in range(5):
        assert client.post("/api/v1/auth/login", json={"password": "wrong"}).status_code == 401
    assert client.post("/api/v1/auth/login", json={"password": PASSWORD}).status_code == 401


def test_small_body_limit_and_malformed_json(fixture):
    client, _ = fixture
    login(client)
    huge = b"{" + b"x" * 2050 + b"}"
    assert client.post("/api/v1/alerts", content=huge,
                       headers={"Content-Type": "application/json"}).status_code == 413
    assert client.post("/api/v1/alerts", content=b"{broken",
                       headers={"Content-Type": "application/json"}).status_code == 400


def test_legacy_sqlite_records_survive_fastapi_migration(tmp_path):
    path = tmp_path / "legacy.sqlite3"
    identifier = str(uuid.uuid4())
    with sqlite3.connect(path) as conn:
        conn.executescript("""
            CREATE TABLE alerts (
              id TEXT PRIMARY KEY, event TEXT NOT NULL, score REAL NOT NULL,
              source TEXT NOT NULL, created_at INTEGER NOT NULL,
              acknowledged INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE settings (
              key TEXT PRIMARY KEY, value INTEGER NOT NULL CHECK(value IN(0,1))
            );
            INSERT INTO settings VALUES ('high_contrast',1), ('large_text',0), ('vibration',0);
        """)
        conn.execute("INSERT INTO alerts VALUES (?,?,?,?,?,?)",
                     (identifier, "car_horn", .8, "simulation", int(time.time()), 1))
    with TestClient(create_app(password=PASSWORD, database_path=path),
                    base_url="http://127.0.0.1:8767") as client:
        login(client)
        records = client.get("/api/v1/alerts").json()["items"]
        assert records[0]["id"] == identifier and records[0]["acknowledged"] is True
        assert client.get("/api/v1/preferences").json()["high_contrast"] is True
        assert client.get("/api/v1/retention").json() == {"days": 30}


def test_no_cors_and_no_cache_on_protected_routes(fixture):
    client, _ = fixture
    response = client.get("/api/v1/alerts", headers={"Origin": "https://other.example"})
    assert response.status_code == 401
    assert "access-control-allow-origin" not in response.headers
    assert response.headers["cache-control"] == "no-store"
