"""Protected retention API exercises authorization, validation, persistence."""
import http.client
import json
import threading
import pytest
from backend.phase2.api import APIServer
from backend.phase2.db import Database

@pytest.fixture
def service(tmp_path):
    local=APIServer(("127.0.0.1",0),Database(tmp_path/"api.sqlite3"),"LongLocalPassword!2026")
    thread=threading.Thread(target=local.serve_forever,daemon=True)
    thread.start()
    try: yield local
    finally:
        local.shutdown()
        local.server_close()
        thread.join(timeout=4)

def request(service,method,path,body=None,cookie=None,origin=None):
    conn=http.client.HTTPConnection("127.0.0.1",service.server_port,timeout=5)
    headers={}
    if body is not None:
        body=json.dumps(body)
        headers["Content-Type"]="application/json"
    if cookie: headers["Cookie"]=cookie
    if origin: headers["Origin"]=origin
    conn.request(method,path,body=body,headers=headers)
    resp=conn.getresponse()
    raw=resp.read()
    value=resp.status,dict(resp.getheaders()),json.loads(raw)
    conn.close()
    return value

def login(service):
    status,headers,_=request(service,"POST","/api/v1/auth/login",{"password":"LongLocalPassword!2026"})
    assert status==200
    return headers["Set-Cookie"].split(";",1)[0]

@pytest.mark.parametrize("method,body",[("GET",None),("PUT",{"days":14})])
def test_retention_requires_auth(service,method,body):
    assert request(service,method,"/api/v1/retention",body)[0]==401

def test_retention_api_roundtrip(service):
    cookie=login(service)
    assert request(service,"GET","/api/v1/retention",cookie=cookie)[2]=={"days":30}
    assert request(service,"PUT","/api/v1/retention",{"days":7},cookie=cookie)[2]=={"days":7}
    assert request(service,"GET","/api/v1/retention",cookie=cookie)[2]=={"days":7}

@pytest.mark.parametrize("value",[0,-10,366,True,"30",None,1.5])
def test_retention_api_rejects_invalid_days(service,value):
    cookie=login(service)
    assert request(service,"PUT","/api/v1/retention",{"days":value},cookie=cookie)[0]==400

def test_retention_api_rejects_extra_fields(service):
    cookie=login(service)
    assert request(service,"PUT","/api/v1/retention",{"days":30,"email":"private"},cookie=cookie)[0]==400

def test_retention_cross_origin_write_rejected(service):
    cookie=login(service)
    assert request(service,"PUT","/api/v1/retention",{"days":3},cookie=cookie,origin="https://attacker.example")[0]==403
