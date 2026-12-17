"""Phase 3.3 regression: preview and personalization assets served locally."""
import http.client
import threading

import pytest

from backend.phase2.api import APIServer
from backend.phase2.db import Database
from pocs.poc10_demo.server import DemoHTTPServer


@pytest.mark.parametrize("mode", ["database", "simulation"])
def test_personalization_assets_and_accessible_controls(tmp_path, mode):
    if mode == "database":
        server = APIServer(("127.0.0.1", 0), Database(tmp_path / "db.sqlite3"),
                           "Strong-Local-Test-Password-2026")
    else:
        server = DemoHTTPServer(("127.0.0.1", 0))
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        conn = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
        conn.request("GET", "/personalization.js")
        response = conn.getresponse()
        module = response.read()
        assert response.status == 200
        assert b"vibrationPattern" in module
        assert b"describePresentation" in module
        conn.close()

        conn = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
        conn.request("GET", "/")
        response = conn.getresponse()
        html = response.read()
        assert response.status == 200
        for marker in [
            b'id="vibration-style"', b'id="visual-style"',
            b'id="preview-presentation"', b'id="preview-vibration"',
            b'id="sample-priority"', b'role="status"',
            b'id="personalization-result"'
        ]:
            assert marker in html
        conn.close()
    finally:
        server.shutdown()
        server.server_close()
        worker.join(timeout=4)
