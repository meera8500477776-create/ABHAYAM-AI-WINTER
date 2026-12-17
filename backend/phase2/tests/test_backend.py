"""Phase 2 SQLite and HTTP integration tests without cloud or user audio."""
from __future__ import annotations

import http.client
import json
import math
import threading
import uuid

import pytest

from backend.phase2.api import APIServer
from backend.phase2.db import (
    DEFAULT_SETTINGS, MAX_HISTORY, Database, InputError, validate_alert,
    validate_settings,
)


@pytest.fixture
def db(tmp_path):
    return Database(tmp_path / "alerts.sqlite3")


@pytest.fixture
def api(db):
    server = APIServer(("127.0.0.1", 0), db, "Test-Local-Password-2026!")
    server._test_token = server.auth.login("Test-Local-Password-2026!")
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def call(server, method, path, data=None, extra=None):
    conn = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
    headers = dict(extra or {})
    headers.setdefault("Cookie", "abhayam_session=" + server._test_token)
    body = None
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        headers.setdefault("Content-Type", "application/json")
    conn.request(method, path, body=body, headers=headers)
    response = conn.getresponse()
    payload = response.read()
    out = response.status, dict(response.getheaders()), json.loads(payload)
    conn.close()
    return out


def valid(source="simulation", event="doorbell", score=0.91):
    return {"source": source, "event": event, "score": score}


def test_empty_database(db):
    assert db.alerts() == []
    assert db.settings() == DEFAULT_SETTINGS


def test_sqlite_state_survives_reopen(db):
    db.add_alert(valid())
    other = Database(db.filename)
    assert len(other.alerts()) == 1


@pytest.mark.parametrize("field,value", [
    ("event", "__proto__"), ("event", "unknown"), ("source", "external"),
    ("source", "AI"), ("score", -0.2), ("score", 1.1),
    ("score", True), ("score", None), ("score", float("nan")),
    ("score", float("inf")), ("score", "0.9"),
])
def test_reject_bad_alert_fields(field, value):
    sample = valid()
    sample[field] = value
    with pytest.raises(InputError):
        validate_alert(sample)


def test_reject_unexpected_fields_to_prevent_pii(db):
    sample = valid()
    sample["location"] = "private home"
    with pytest.raises(InputError):
        db.add_alert(sample)


def test_reject_missing_fields(db):
    with pytest.raises(InputError):
        db.add_alert({"event": "doorbell"})


@pytest.mark.parametrize("bad", [
    {"high_contrast": True, "large_text": False},
    {"high_contrast": 1, "large_text": False, "vibration": False},
    {"high_contrast": "yes", "large_text": False, "vibration": False},
    {"high_contrast": False, "large_text": False, "vibration": False, "email": "test@example.com"},
    None,
])
def test_reject_bad_preferences(db, bad):
    with pytest.raises(InputError):
        db.save_settings(bad)


def test_preferences_persist_after_reopen(db):
    expected = {"high_contrast": True, "large_text": True, "vibration": False}
    assert db.save_settings(expected) == expected
    assert Database(db.filename).settings() == expected


def test_alert_has_uuid_and_safe_fields(db):
    result = db.add_alert(valid(source="local_model", event="car_horn"))
    assert str(uuid.UUID(result["id"])) == result["id"]
    assert result["source"] == "local_model"
    assert set(result) == {"id", "event", "score", "source", "created_at", "acknowledged"}


def test_acknowledge_is_idempotent(db):
    item = db.add_alert(valid())
    assert db.acknowledge(item["id"])["acknowledged"]
    assert db.acknowledge(item["id"])["acknowledged"]


def test_missing_ack_id_yields_none(db):
    assert db.acknowledge(str(uuid.uuid4())) is None


def test_bad_ack_id_rejected(db):
    with pytest.raises(InputError):
        db.acknowledge("../user")


def test_retention_limit(db):
    for i in range(MAX_HISTORY + 3):
        db.add_alert(valid(score=(i % 100)/100))
    assert len(db.alerts(limit=100)) == 100
    with db._connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM alerts").fetchone()[0] == MAX_HISTORY


def test_delete_history_is_permanent(db):
    db.add_alert(valid())
    assert db.delete_alerts() == 1
    assert Database(db.filename).alerts() == []


@pytest.mark.parametrize("limit", [-1, 0, 101, None, True, "10"])
def test_bad_limit_rejected(db, limit):
    with pytest.raises(InputError):
        db.alerts(limit)


def test_api_health_never_claims_cloud_integration(api):
    status, headers, body = call(api, "GET", "/health")
    assert status == 200
    assert body == {"status": "ok", "storage": "local_sqlite"}
    assert headers["Cache-Control"] == "no-store"
    assert headers["X-Content-Type-Options"] == "nosniff"


def test_api_create_list_ack_clear(api):
    code, headers, created = call(api, "POST", "/api/v1/alerts", valid())
    assert code == 201 and created["event"] == "doorbell"
    code, _, rows = call(api, "GET", "/api/v1/alerts?limit=5")
    assert code == 200 and len(rows["items"]) == 1
    ident = created["id"]
    code, _, acknowledged = call(api, "PATCH", "/api/v1/alerts/" + ident + "/ack")
    assert code == 200 and acknowledged["acknowledged"] is True
    code, _, cleared = call(api, "DELETE", "/api/v1/alerts")
    assert code == 200 and cleared == {"deleted": 1}
    assert call(api, "GET", "/api/v1/alerts")[2] == {"items": []}


def test_api_settings_round_trip(api):
    expected = {"high_contrast": True, "large_text": False, "vibration": True}
    assert call(api, "PUT", "/api/v1/preferences", expected)[2] == expected
    assert call(api, "GET", "/api/v1/preferences")[2] == expected


@pytest.mark.parametrize("method,path", [
    ("GET", "/anything"), ("POST", "/anything"),
    ("PUT", "/anything"), ("PATCH", "/api/v1/alerts/wrong"),
    ("DELETE", "/anything"),
])
def test_unknown_routes_return_404(api, method, path):
    assert call(api, method, path)[0] == 404


def test_api_forbids_cross_origin_writes(api):
    code, _, _ = call(api, "POST", "/api/v1/alerts", valid(), {"Origin": "https://elsewhere.example"})
    assert code == 403
    assert call(api, "GET", "/api/v1/alerts")[2]["items"] == []


def test_api_forbids_dns_rebinding(api):
    code, _, _ = call(api, "GET", "/health", extra={"Host": "attacker.invalid"})
    assert code == 403


def test_api_rejects_wrong_content_type(api):
    code, _, _ = call(api, "POST", "/api/v1/alerts", valid(), {"Content-Type": "text/plain"})
    assert code == 400


@pytest.mark.parametrize("limit", ["0", "101", "abc", "2&limit=4", "2&other=1"])
def test_invalid_query(api, limit):
    assert call(api, "GET", "/api/v1/alerts?limit=" + limit)[0] == 400


def test_api_requires_loopback_bind(db):
    with pytest.raises(ValueError):
        APIServer(("0.0.0.0", 0), db, "Test-Local-Password-2026!")


def test_no_private_audio_columns(db):
    with db._connect() as conn:
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(alerts)")}
    assert columns == {"id", "event", "score", "source", "created_at", "acknowledged"}
