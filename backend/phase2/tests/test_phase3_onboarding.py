"""Same-origin onboarding asset coverage for Phase 3.2."""
import http.client
import threading
import pytest
from backend.phase2.api import APIServer
from backend.phase2.db import Database
from pocs.poc10_demo.server import DemoHTTPServer

@pytest.mark.parametrize("mode",["database","simulation"])
def test_onboarding_module_and_hooks_on_supported_servers(tmp_path,mode):
    if mode=="database":
        server=APIServer(("127.0.0.1",0),Database(tmp_path/"app.sqlite3"),"SomeLongPassword123!@")
    else:
        server=DemoHTTPServer(("127.0.0.1",0))
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try:
        conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
        conn.request("GET","/onboarding.js")
        response=conn.getresponse()
        source=response.read()
        assert response.status==200
        assert b"describeMode" in source
        conn.close()
        conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
        conn.request("GET","/")
        response=conn.getresponse()
        html=response.read()
        assert response.status==200
        for marker in [b'id="getting-started"',b'id="experience-mode"',
                       b'id="experience-description"',b'href="#getting-started"',
                       b'<details class="privacy-details">',b'aria-labelledby="start-title"']:
            assert marker in html
        conn.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
