"""Phase 2.5 full same-origin auth, WAV inference, alert persistence integration.

Fake predictor proves connectivity and privacy, NOT real pretrained-model accuracy.
"""
from __future__ import annotations
import http.client
import io
import json
import threading
import wave
from pathlib import Path

import numpy as np
import pytest

from backend.phase2.db import Database
from backend.phase2.unified import UnifiedServer


PASSWORD="OfflineIntegrationPassword!2026"

class FakeModel:
    def __init__(self,fail=False):
        self.calls=0
        self.fail=fail
    def predict(self,waveform):
        self.calls+=1
        assert waveform.dtype==np.float32
        assert waveform.shape==(16000,)
        if self.fail: raise RuntimeError("private model path")
        return np.asarray([[0.94,0.02]],dtype=np.float32), ["Doorbell","Music"]

def wav():
    out=io.BytesIO()
    with wave.open(out,"wb") as recording:
        recording.setnchannels(1)
        recording.setsampwidth(2)
        recording.setframerate(16000)
        recording.writeframes(b"\x00\x00"*16000)
    return out.getvalue()

@pytest.fixture
def service(tmp_path):
    model=FakeModel()
    db=Database(tmp_path/"local.sqlite3")
    server=UnifiedServer(("127.0.0.1",0),db,PASSWORD,model)
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try: yield server,model
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=4)

def req(server,method,path,body=None,headers=None):
    conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=6)
    conn.request(method,path,body=body,headers=headers or {})
    response=conn.getresponse()
    data=response.read()
    out=response.status,dict(response.getheaders()),data
    conn.close()
    return out

def parsed(result):
    return json.loads(result[2])

def login(server):
    response=req(server,"POST","/api/v1/auth/login",
                 json.dumps({"password":PASSWORD}).encode(),{"Content-Type":"application/json"})
    assert response[0]==200
    return response[1]["Set-Cookie"].split(";",1)[0]

def test_complete_model_to_dashboard_and_opt_in_storage(service):
    server,model=service
    assert req(server,"GET","/")[0]==200
    cookie=login(server)
    assert parsed(req(server,"GET","/api/v1/auth/status",headers={"Cookie":cookie}))=={"authenticated":True}
    status,headers,result=req(server,"POST","/api/classify",wav(),
                              {"Cookie":cookie,"Content-Type":"audio/wav"})
    assert status==200 and model.calls==1
    detections=json.loads(result)["detections"]
    assert detections[0]["event"]=="doorbell"
    assert detections[0]["score"]==pytest.approx(.94,abs=.001)
    # Classification alone never writes alerts: user must explicitly opt in via
    # separate API call from browser.
    assert parsed(req(server,"GET","/api/v1/alerts",headers={"Cookie":cookie}))=={"items":[]}
    created=req(server,"POST","/api/v1/alerts",
                json.dumps({"event":"doorbell","score":.94,"source":"local_model"}).encode(),
                {"Cookie":cookie,"Content-Type":"application/json"})
    assert created[0]==201
    stored=parsed(req(server,"GET","/api/v1/alerts",headers={"Cookie":cookie}))["items"]
    assert len(stored)==1 and stored[0]["source"]=="local_model"
    dbcols={row["name"] for row in server.db._connect().execute("PRAGMA table_info(alerts)")}
    assert "audio" not in dbcols and "waveform" not in dbcols

def test_classification_requires_login_before_reading_audio(service):
    server,model=service
    result=req(server,"POST","/api/classify",wav(),{"Content-Type":"audio/wav"})
    assert result[0]==401
    assert model.calls==0

@pytest.mark.parametrize("path",[
    "/","/index.html","/unified-mode.js","/app.js","/auth-ui.js",
    "/persistence.js","/microphone.js","/mic-worklet.js","/styles.css"
])
def test_static_resources_served_same_origin(service,path):
    server,_=service
    code,headers,body=req(server,"GET",path)
    assert code==200
    assert body
    assert headers.get("Cache-Control")=="no-store"
    assert "script-src 'self'" in headers["Content-Security-Policy"]

def test_page_uses_unified_mode_not_disabled_backend_mode(service):
    server,_=service
    status,headers,body=req(server,"GET","/")
    assert b"unified-mode.js" in body
    assert b'<script type="module" src="./backend-mode.js">' not in body
    assert "microphone=(self)" in headers["Permissions-Policy"]

def test_health_distinguishes_local_model_and_auth(service):
    server,_=service
    info=parsed(req(server,"GET","/api/health"))
    assert info["mode"]=="local_model" and info["authenticated"] is False
    cookie=login(server)
    assert parsed(req(server,"GET","/api/health",headers={"Cookie":cookie}))["authenticated"] is True

def test_audio_rejected_cross_origin(service):
    server,model=service
    cookie=login(server)
    response=req(server,"POST","/api/classify",wav(),
                 {"Cookie":cookie,"Content-Type":"audio/wav","Origin":"https://attacker.test"})
    assert response[0]==403 and model.calls==0

def test_host_header_rejected(service):
    server,model=service
    cookie=login(server)
    response=req(server,"POST","/api/classify",wav(),
                 {"Cookie":cookie,"Content-Type":"audio/wav","Host":"attacker.invalid"})
    assert response[0]==403 and model.calls==0

def test_rejects_unsupported_wav(service):
    server,model=service
    cookie=login(server)
    assert req(server,"POST","/api/classify",b"bad-file-contents"*4,
               {"Cookie":cookie,"Content-Type":"audio/wav"})[0]==422
    assert model.calls==0

def test_wrong_mime_rejected(service):
    server,model=service
    cookie=login(server)
    assert req(server,"POST","/api/classify",wav(),{"Cookie":cookie,
               "Content-Type":"text/plain"})[0]==415
    assert model.calls==0

def test_oversize_rejected_before_inference(service):
    server,model=service
    cookie=login(server)
    body=b"x"*325000
    assert req(server,"POST","/api/classify",body,{"Cookie":cookie,
               "Content-Type":"audio/wav"})[0]==413
    assert model.calls==0

def test_missing_model_is_error_not_synthetic_demo(tmp_path):
    with pytest.raises(ValueError):
        UnifiedServer(("127.0.0.1",0),Database(tmp_path/"test.sqlite3"),PASSWORD,None)

def test_backend_unified_is_loopback_only(tmp_path):
    with pytest.raises(ValueError):
        UnifiedServer(("0.0.0.0",0),Database(tmp_path/"test.sqlite3"),PASSWORD,FakeModel())

def test_temporary_audio_removed_after_success(service,monkeypatch):
    import backend.phase2.unified as unified
    server,_=service
    cookie=login(server)
    real=unified.tempfile.NamedTemporaryFile
    paths=[]
    def intercepted(*a,**kw):
        result=real(*a,**kw)
        paths.append(result.name)
        return result
    monkeypatch.setattr(unified.tempfile,"NamedTemporaryFile",intercepted)
    assert req(server,"POST","/api/classify",wav(),
               {"Cookie":cookie,"Content-Type":"audio/wav"})[0]==200
    assert paths and all(not Path(name).exists() for name in paths)

def test_inference_failure_never_leaks_details_or_keeps_audio(tmp_path,monkeypatch):
    from backend.phase2 import unified
    model=FakeModel(fail=True)
    server=UnifiedServer(("127.0.0.1",0),Database(tmp_path/"database.sqlite3"),PASSWORD,model)
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    paths=[]
    real=unified.tempfile.NamedTemporaryFile
    def intercepted(*args,**kwargs):
        result=real(*args,**kwargs)
        paths.append(result.name)
        return result
    monkeypatch.setattr(unified.tempfile,"NamedTemporaryFile",intercepted)
    try:
        cookie=login(server)
        result=req(server,"POST","/api/classify",wav(),{"Cookie":cookie,"Content-Type":"audio/wav"})
        assert result[0]==500
        assert b"private model path" not in result[2]
        assert paths and not Path(paths[0]).exists()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=4)
