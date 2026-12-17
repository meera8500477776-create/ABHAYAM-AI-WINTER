"""POC-07 localhost API tests with a fake classifier (no pretrained model)."""
from __future__ import annotations

import http.client
import io
import json
import threading
import wave

import numpy as np
import pytest

from pocs.poc07_local_integration.server import LocalHTTPServer, MAX_BODY


def wav_bytes(rate=16000, channels=1, seconds=1):
    data = io.BytesIO()
    with wave.open(data, "wb") as f:
        f.setnchannels(channels)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(b"\x00\x00" * int(rate * seconds) * channels)
    return data.getvalue()


class FakeModel:
    def __init__(self):
        self.calls = 0

    def predict(self, waveform):
        self.calls += 1
        assert isinstance(waveform, np.ndarray)
        assert waveform.shape == (16000,)
        return np.array([[0.96, 0.15]], dtype=np.float32), ["Doorbell", "Music"]


@pytest.fixture
def server():
    fake = FakeModel()
    local = LocalHTTPServer(("127.0.0.1", 0), fake)
    worker = threading.Thread(target=local.serve_forever, daemon=True)
    worker.start()
    try:
        yield local, fake
    finally:
        local.shutdown()
        local.server_close()
        worker.join(timeout=3)


def call(server, method, path, body=None, headers=None):
    conn = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
    conn.request(method, path, body=body, headers=headers or {})
    res = conn.getresponse()
    payload = res.read()
    out = res.status, dict(res.getheaders()), payload
    conn.close()
    return out


def test_end_to_end_real_wav_fake_model_returns_classification(server):
    local, fake = server
    code, headers, data = call(local, "POST", "/api/classify", wav_bytes(),
                               {"Content-Type": "audio/wav", "Origin": f"http://127.0.0.1:{local.server_port}"})
    result = json.loads(data)
    assert code == 200
    assert result["mode"] == "local_model"
    assert result["detections"][0]["event"] == "doorbell"
    assert result["detections"][0]["score"] == pytest.approx(0.96)
    assert "uncalibrated" in result["warning"]
    assert headers["Cache-Control"] == "no-store"
    assert fake.calls == 1


@pytest.mark.parametrize("path,expected", [
    ("/", 200), ("/index.html", 200), ("/app.js", 200),
    ("/alerts.js", 200), ("/live.js", 200), ("/styles.css", 200),
    ("/secrets", 404), ("/../README.md", 404), ("/api/classify", 404),
    ("/index.html?x=y", 404),
])
def test_static_files_are_allowlisted(server, path, expected):
    status, headers, data = call(server[0], "GET", path)
    assert status == expected
    assert "nosniff" == headers["X-Content-Type-Options"]


def test_blocks_cross_origin_requests(server):
    local, fake = server
    status, _, data = call(local, "POST", "/api/classify", wav_bytes(),
                          {"Content-Type": "audio/wav", "Origin": "https://evil.example"})
    assert status == 403
    assert fake.calls == 0


def test_blocks_wrong_media_type(server):
    local, fake = server
    status, _, data = call(local, "POST", "/api/classify", wav_bytes(), {"Content-Type": "application/json"})
    assert status == 415
    assert fake.calls == 0


@pytest.mark.parametrize("body", [b"x" * 44, wav_bytes(rate=8000), wav_bytes(channels=2)])
def test_invalid_wav_is_rejected_without_model_inference(server, body):
    local, fake = server
    status, _, data = call(local, "POST", "/api/classify", body, {"Content-Type": "audio/wav"})
    assert status == 422
    assert fake.calls == 0


def test_oversized_payload_rejected_before_reading(server):
    local, fake = server
    status, _, data = call(local, "POST", "/api/classify", b"fake",
                          {"Content-Type": "audio/wav", "Content-Length": str(MAX_BODY+1)})
    assert status == 413
    assert fake.calls == 0


def test_no_model_fallback_when_model_missing(tmp_path):
    from pocs.poc05_sound_recognition.detector import AudioError, LocalYAMNet
    with pytest.raises(AudioError):
        LocalYAMNet(tmp_path / "missing")


def test_listens_only_on_loopback():
    with pytest.raises(ValueError):
        LocalHTTPServer(("0.0.0.0", 0), FakeModel())


def test_get_has_content_security_policy(server):
    status, headers, _ = call(server[0], "GET", "/")
    assert status == 200
    assert "connect-src 'self'" in headers["Content-Security-Policy"]

def test_rejects_untrusted_host_header(server):
    local, fake = server
    code, _, _ = call(local, "POST", "/api/classify", wav_bytes(),
                      {"Content-Type": "audio/wav", "Host": "attacker.example"})
    assert code == 403
    assert fake.calls == 0


def test_rejects_untrusted_host_on_static_assets(server):
    code, _, _ = call(server[0], "GET", "/", headers={"Host": "attacker.example"})
    assert code == 403
