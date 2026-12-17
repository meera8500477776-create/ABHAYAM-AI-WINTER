import http.client
import json
import threading

import pytest

from pocs.poc10_demo.server import DemoHTTPServer


@pytest.fixture
def demo():
    server = DemoHTTPServer(("127.0.0.1", 0))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


def req(server, method, path, *, host=None, body=None):
    connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
    headers = {"Host": host} if host else {}
    if body:
        headers["Content-Type"] = "audio/wav"
    connection.request(method, path, body=body, headers=headers)
    response = connection.getresponse()
    data = response.read()
    out = response.status, dict(response.getheaders()), data
    connection.close()
    return out


@pytest.mark.parametrize("path,expectation", [
    ("/", 200), ("/index.html", 200), ("/app.js", 200),
    ("/alerts.js", 200), ("/microphone.js", 200),
    ("/mic-worklet.js", 200), ("/live.js", 200),
    ("/connection.js", 200), ("/styles.css", 200), ("/demo-mode.js", 200),
    ("/anything-else", 404), ("/../../private", 404), ("/?test=1", 404),
])
def test_static_assets_are_allowlisted(demo, path, expectation):
    status, headers, _ = req(demo, "GET", path)
    assert status == expectation
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["Cache-Control"] == "no-store"


def test_demo_homepage_discloses_simulation_mode(demo):
    status, headers, body = req(demo, "GET", "/")
    assert status == 200
    assert b"demo-mode.js" in body
    assert b"Demonstration only" in body
    assert "microphone=()" in headers["Permissions-Policy"]


def test_health_does_not_pretend_ai_ready(demo):
    status, _, raw = req(demo, "GET", "/api/health")
    assert status == 200
    assert json.loads(raw) == {"status": "demo", "mode": "simulation_only"}


@pytest.mark.parametrize("path", ["/api/classify", "/upload", "/"])
def test_audio_post_is_unavailable_in_demo(demo, path):
    status, _, raw = req(demo, "POST", path, body=b"RIFF" + bytes(40))
    assert status == 503
    assert b"simulation-only" in raw


def test_host_restriction_for_read_and_write(demo):
    assert req(demo, "GET", "/", host="malicious.example")[0] == 403
    assert req(demo, "POST", "/api/classify", host="malicious.example", body=b"RIFF")[0] == 403


def test_demo_never_binds_to_lan():
    with pytest.raises(ValueError):
        DemoHTTPServer(("0.0.0.0", 0))
