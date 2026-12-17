"""Same-origin, localhost-only WAV classification server for ABHAYAM POC-07.

No recording, telemetry, cloud calls, or persistent audio. A real local YAMNet
SavedModel is required to launch the CLI; tests inject a fake predictor.
"""
from __future__ import annotations

import argparse
import json
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import urlsplit

from pocs.poc05_sound_recognition.detector import (
    AudioError, LocalYAMNet, MAX_SECONDS, SAMPLE_RATE, recognize,
)

WEB_ROOT = Path(__file__).resolve().parents[2] / "web" / "poc06"
MAX_BODY = SAMPLE_RATE * MAX_SECONDS * 2 + 4096
ALLOWED_PATHS = {
    "/": "index.html",
    "/index.html": "index.html",
    "/app.js": "app.js", "/history-filters.js": "history-filters.js",
    "/alerts.js": "alerts.js",
    "/styles.css": "styles.css",
    "/live.js": "live.js",
    "/connection.js": "connection.js",
    "/persistence.js": "persistence.js",
    "/auth-ui.js": "auth-ui.js",
    "/onboarding.js": "onboarding.js", "/personalization.js": "personalization.js", "/feature-access.js": "feature-access.js",
    "/microphone.js": "microphone.js",
    "/mic-worklet.js": "mic-worklet.js",
}
MIME = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8"}


class LocalHTTPServer(ThreadingHTTPServer):
    """Server with injectable classifier; serialize TensorFlow inference calls."""
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address: tuple[str, int], predictor):
        if address[0] not in {"127.0.0.1", "localhost"}:
            raise ValueError("Only a loopback network binding is allowed")
        self.predictor = predictor
        self.inference_lock = Lock()
        super().__init__(address, LocalHandler)


class LocalHandler(BaseHTTPRequestHandler):
    server: LocalHTTPServer

    def log_message(self, format, *args):
        """Do not log user filenames, file content or query parameters."""
        pass

    def _headers(self, status: int, kind: str, length: int):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(length))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Permissions-Policy", "microphone=(self), camera=(), geolocation=()")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; worker-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()

    def _json(self, code: int, data: dict):
        payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self._headers(code, "application/json; charset=utf-8", len(payload))
        self.wfile.write(payload)

    def _local_host(self) -> bool:
        """Reject DNS rebinding and arbitrary Host headers."""
        host = self.headers.get("Host", "")
        return host in {
            f"127.0.0.1:{self.server.server_port}",
            f"localhost:{self.server.server_port}",
        }

    def do_GET(self):
        if not self._local_host():
            self._json(403, {"error": "Untrusted host"})
            return
        if self.path == "/api/health":
            self._json(200, {"status": "ready", "mode": "local_model"})
            return
        name = ALLOWED_PATHS.get(urlsplit(self.path).path)
        if name is None or "?" in self.path or "#" in self.path:
            self._json(404, {"error": "Not found"})
            return
        asset = WEB_ROOT / name
        try:
            data = asset.read_bytes()
        except OSError:
            self._json(500, {"error": "Dashboard asset unavailable"})
            return
        self._headers(200, MIME[asset.suffix], len(data))
        self.wfile.write(data)

    def do_POST(self):
        if not self._local_host():
            self._json(403, {"error": "Untrusted host"})
            return
        if self.path != "/api/classify":
            self._json(404, {"error": "Not found"})
            return
        # Same-origin browser request only. A missing Origin is permitted for
        # local CLI testing; cross-site browser Origins are explicitly rejected.
        origin = self.headers.get("Origin")
        host = self.headers.get("Host", "")
        if origin:
            parsed = urlsplit(origin)
            if parsed.scheme != "http" or parsed.netloc != host or parsed.path:
                self._json(403, {"error": "Cross-origin requests not allowed"})
                return
        if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() not in {"audio/wav", "audio/x-wav", "audio/wave"}:
            self._json(415, {"error": "Expected WAV audio content type"})
            return
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            self._json(411, {"error": "Content-Length required"})
            return
        if length < 44 or length > MAX_BODY:
            self._json(413, {"error": "WAV file length outside accepted range"})
            return
        raw = self.rfile.read(length)
        if len(raw) != length:
            self._json(400, {"error": "Incomplete upload"})
            return
        tmp: Path | None = None
        try:
            # Delete from disk immediately following inference.
            with tempfile.NamedTemporaryFile(mode="wb", suffix=".wav", prefix="abhayam-", delete=False) as f:
                tmp = Path(f.name)
                f.write(raw)
            with self.server.inference_lock:
                detections = recognize(tmp, self.server.predictor)
            self._json(200, {"mode": "local_model", "source": "uploaded_wav", "detections": [
                {"event": d.event, "score": d.score} for d in detections
            ], "warning": "Model scores are uncalibrated. Never rely on this for safety-critical alerts."})
        except AudioError:
            self._json(422, {"error": "Invalid or unsupported WAV recording"})
        except Exception:
            # Avoid exposing model paths, exceptions and recording details.
            self._json(500, {"error": "Local model inference failed"})
        finally:
            if tmp is not None:
                tmp.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description="ABHAYAM local-only WAV inference server")
    parser.add_argument("--model-dir", required=True, help="Existing local YAMNet SavedModel folder")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args(argv)
    if not 1024 <= args.port <= 65535:
        parser.error("Port must be between 1024 and 65535")
    predictor = LocalYAMNet(args.model_dir)  # No fake model fallback.
    server = LocalHTTPServer(("127.0.0.1", args.port), predictor)
    print(f"ABHAYAM local audio demo: http://127.0.0.1:{args.port}")
    print("Audio is processed only on this computer, then removed.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
