"""Local authentication, session expiration and API access control tests."""
import http.client
import json
import threading

import pytest

from backend.phase2.api import APIServer
from backend.phase2.auth import LocalAuth, AuthError, SESSION_SECONDS, MAX_LOGIN_FAILURES
from backend.phase2.db import Database

PASSWORD = "ExampleLocalOnlyPassword!2026"


@pytest.fixture
def server(tmp_path):
    local = APIServer(("127.0.0.1", 0), Database(tmp_path / "test.sqlite3"), PASSWORD)
    thread = threading.Thread(target=local.serve_forever, daemon=True)
    thread.start()
    try:
        yield local
    finally:
        local.shutdown()
        local.server_close()
        thread.join(timeout=3)


def request(server, method, path, body=None, cookie=None, origin=None, host=None):
    conn = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
    headers = {}
    if body is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(body)
    if cookie:
        headers["Cookie"] = cookie
    if origin:
        headers["Origin"] = origin
    if host:
        headers["Host"] = host
    conn.request(method, path, body=body, headers=headers)
    response = conn.getresponse()
    data = response.read()
    result = response.status, dict(response.getheaders()), json.loads(data)
    conn.close()
    return result


def login(server):
    code, headers, body = request(server, "POST", "/api/v1/auth/login", {"password": PASSWORD})
    assert code == 200 and body["authenticated"] is True
    return headers["Set-Cookie"].split(";", 1)[0]


@pytest.mark.parametrize("method,path,body", [
    ("GET", "/api/v1/alerts", None),
    ("POST", "/api/v1/alerts", {"event": "doorbell", "score": .91, "source": "simulation"}),
    ("DELETE", "/api/v1/alerts", None),
    ("GET", "/api/v1/preferences", None),
    ("PUT", "/api/v1/preferences", {"high_contrast": True, "large_text": False, "vibration": False}),
    ("PATCH", "/api/v1/alerts/123e4567-e89b-42d3-a456-426614174000/ack", None),
])
def test_unauthenticated_data_routes_denied(server, method, path, body):
    assert request(server, method, path, body)[0] == 401


def test_login_session_and_logout(server):
    assert request(server, "GET", "/api/v1/auth/status")[2] == {"authenticated": False}
    cookie = login(server)
    assert request(server, "GET", "/api/v1/auth/status", cookie=cookie)[2] == {"authenticated": True}
    assert request(server, "GET", "/api/v1/alerts", cookie=cookie)[0] == 200
    code, headers, body = request(server, "POST", "/api/v1/auth/logout", cookie=cookie)
    assert code == 200 and body == {"authenticated": False}
    assert "Max-Age=0" in headers["Set-Cookie"]
    assert request(server, "GET", "/api/v1/alerts", cookie=cookie)[0] == 401


def test_secure_cookie_properties(server):
    _, headers, _ = request(server, "POST", "/api/v1/auth/login", {"password": PASSWORD})
    value = headers["Set-Cookie"]
    assert "HttpOnly" in value and "SameSite=Strict" in value
    assert "Path=/" in value
    assert "Max-Age=1800" in value
    assert PASSWORD not in value


def test_wrong_password_does_not_issue_cookie(server):
    status, headers, body = request(server, "POST", "/api/v1/auth/login", {"password": "wrong"})
    assert status == 401
    assert "Set-Cookie" not in headers
    assert "wrong" not in str(body)


def test_cross_site_login_rejected(server):
    status, _, _ = request(server, "POST", "/api/v1/auth/login",
                           {"password": PASSWORD}, origin="https://malicious.example")
    assert status == 403


def test_cross_origin_authenticated_write_rejected(server):
    cookie = login(server)
    assert request(server, "DELETE", "/api/v1/alerts",
                   cookie=cookie, origin="https://malicious.example")[0] == 403


def test_bad_host_rejected_before_login(server):
    assert request(server, "POST", "/api/v1/auth/login",
                   {"password": PASSWORD}, host="attacker.invalid")[0] == 403


def test_empty_or_missing_password_configuration_rejected(tmp_path):
    with pytest.raises(AuthError):
        APIServer(("127.0.0.1", 0), Database(tmp_path / "db.sqlite3"), "short")


def test_expiring_opaque_session():
    now = [100.0]
    auth = LocalAuth(PASSWORD, clock=lambda: now[0])
    token = auth.login(PASSWORD)
    assert token and auth.authenticated(token)
    now[0] += SESSION_SECONDS + 0.1
    assert not auth.authenticated(token)


def test_five_bad_attempts_temporarily_lock_account():
    now = [100.0]
    auth = LocalAuth(PASSWORD, clock=lambda: now[0])
    for _ in range(MAX_LOGIN_FAILURES):
        assert auth.login("wrong") is None
    assert auth.login(PASSWORD) is None
    now[0] += 61
    assert auth.login(PASSWORD) is not None


def test_invalid_cookie_never_authenticates():
    auth = LocalAuth(PASSWORD)
    for header in [None, "", "anything=anything", "abhayam_session=invalid"]:
        token = auth.cookie_token(header)
        assert not auth.authenticated(token)


def test_logout_revokes_only_one_session():
    auth = LocalAuth(PASSWORD)
    first, second = auth.login(PASSWORD), auth.login(PASSWORD)
    auth.logout(first)
    assert not auth.authenticated(first)
    assert auth.authenticated(second)


def test_untrusted_fields_in_login_rejected(server):
    assert request(server, "POST", "/api/v1/auth/login", 
                   {"password": PASSWORD, "email": "not-collected@example.com"})[0] == 400
