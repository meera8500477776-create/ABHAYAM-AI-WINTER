"""Phase 3.1 regression: accessible dashboard assets over all local server modes."""
import http.client
import json
import threading
import pytest
from backend.phase2.api import APIServer
from backend.phase2.db import Database
from pocs.poc10_demo.server import DemoHTTPServer

@pytest.mark.parametrize("mode",["database","simulation"])
def test_history_filter_asset_is_served_and_html_has_accessibility_hooks(tmp_path,mode):
    if mode=="database":
        server=APIServer(("127.0.0.1",0),Database(tmp_path/"phase3.sqlite3"),"A-Long-Test-Password!2026")
    else:
        server=DemoHTTPServer(("127.0.0.1",0))
    t=threading.Thread(target=server.serve_forever,daemon=True)
    t.start()
    try:
        conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
        conn.request("GET","/history-filters.js")
        response=conn.getresponse()
        content=response.read()
        assert response.status==200
        assert b"filterHistory" in content
        conn.close()
        conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
        conn.request("GET","/")
        response=conn.getresponse()
        html=response.read()
        assert response.status==200
        for marker in [b'href="#preview"', b'id="history-filter"', b'id="alert-summary"',
                       b'aria-live="polite"', b'id="local-account"', b'id="saved-data"']:
            assert marker in html
        conn.close()
    finally:
        server.shutdown()
        server.server_close()
        t.join(timeout=3)
