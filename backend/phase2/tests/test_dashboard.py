"""Integration verification: one local origin serves dashboard and SQLite API."""
import http.client
import json
import threading
import pytest
from backend.phase2.api import APIServer
from backend.phase2.db import Database

@pytest.fixture
def service(tmp_path):
    server=APIServer(("127.0.0.1",0),Database(tmp_path/"db.sqlite3"),"Test-Local-Password-2026!")
    server._test_token=server.auth.login("Test-Local-Password-2026!")
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=4)

def call(server,method,path,content=None,headers=None):
    client=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
    headers=dict(headers or {})
    headers.setdefault("Cookie", "abhayam_session=" + server._test_token)
    client.request(method,path,body=content,headers=headers)
    reply=client.getresponse()
    data=reply.read()
    status=reply.status
    headers=dict(reply.getheaders())
    client.close()
    return status,headers,data

@pytest.mark.parametrize("path",["/","/index.html","/styles.css","/app.js","/alerts.js",
    "/persistence.js","/backend-mode.js","/connection.js","/live.js",
    "/microphone.js","/mic-worklet.js"])
def test_dashboard_assets_are_served_from_api_origin(service,path):
    status,headers,content=call(service,"GET",path)
    assert status==200
    assert content
    assert headers["X-Content-Type-Options"]=="nosniff"

def test_homepage_loads_backend_only_mode(service):
    code,headers,body=call(service,"GET","/")
    assert code==200
    assert b"backend-mode.js" in body
    assert b"save-history" in body
    assert "microphone=()" in headers["Permissions-Policy"]

def test_asset_access_does_not_escape_allowlist(service):
    assert call(service,"GET","/../../private")[0]==404
    assert call(service,"GET","/index.html?secret=1")[0]==404

def test_cross_origin_browser_write_denied(service):
    body=json.dumps({"event":"doorbell","score":.9,"source":"simulation"}).encode()
    headers={"Content-Type":"application/json","Origin":"https://other-site.test"}
    assert call(service,"POST","/api/v1/alerts",body,headers)[0]==403
    status,_,records=call(service,"GET","/api/v1/alerts")
    assert json.loads(records)["items"]==[]

def test_same_origin_browser_can_save_and_restore(service):
    origin=f"http://127.0.0.1:{service.server_port}"
    body=json.dumps({"event":"doorbell","score":.91,"source":"simulation"}).encode()
    status,_,record=call(service,"POST","/api/v1/alerts",body,
        {"Content-Type":"application/json","Origin":origin})
    assert status==201
    alert=json.loads(record)
    assert alert["event"]=="doorbell"
    status,_,stored=call(service,"GET","/api/v1/alerts?limit=30")
    assert len(json.loads(stored)["items"])==1
    path="/api/v1/alerts/"+alert["id"]+"/ack"
    assert call(service,"PATCH",path,headers={"Origin":origin})[0]==200
    assert call(service,"DELETE","/api/v1/alerts",headers={"Origin":origin})[0]==200
    assert json.loads(call(service,"GET","/api/v1/alerts")[2])["items"]==[]
