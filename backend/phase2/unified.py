"""Authenticated single-origin sound recognition + SQLite API for local ABHAYAM.

Audio is opt-in and is never added to the database. Uses an already installed
YAMNet model or an injected fake predictor in automated integration tests.
"""
from __future__ import annotations

import argparse
import json
import os
import tempfile
from pathlib import Path
from threading import Lock
from urllib.parse import urlsplit

from backend.phase2.api import APIHandler, APIServer, WEB_ROOT, MIME
from backend.phase2.db import Database
from pocs.poc05_sound_recognition.detector import (
    AudioError, LocalYAMNet, MAX_SECONDS, SAMPLE_RATE, recognize,
)

MAX_AUDIO = SAMPLE_RATE * MAX_SECONDS * 2 + 4096
AUDIO_MIMES = {"audio/wav", "audio/x-wav", "audio/wave"}


class UnifiedHandler(APIHandler):
    """Augment authenticated data API with explicit local-model sound inference."""

    def _serve_asset(self, path: str) -> bool:
        # The common dashboard, existing auth panel, microphone script and
        # all storage controls come from the same origin.
        if path == "/unified-mode.js":
            filename = "unified-mode.js"
            try:
                payload = (WEB_ROOT / filename).read_bytes()
            except OSError:
                self._respond(500, {"error": "Interface unavailable"})
                return True
            self._binary(200, payload, MIME[".js"])
            return True
        from backend.phase2.api import ASSETS
        filename = ASSETS.get(path)
        if filename is None:
            return False
        try:
            payload = (WEB_ROOT / filename).read_bytes()
            if filename == "index.html":
                payload = payload.replace(
                    b"</head>",
                    b'<script type="module" src="./unified-mode.js"></script></head>'
                )
        except OSError:
            self._respond(500, {"error": "Interface unavailable"})
            return True
        self._binary(200, payload, MIME[Path(filename).suffix])
        return True

    def _binary(self, code: int, payload: bytes, kind: str):
        self.send_response(code)
        for key, value in {
            "Content-Type": kind,
            "Content-Length": str(len(payload)),
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Cross-Origin-Resource-Policy": "same-origin",
            "Permissions-Policy": "microphone=(self), camera=(), geolocation=()",
            "Content-Security-Policy": (
                "default-src 'self'; script-src 'self'; style-src 'self'; "
                "connect-src 'self'; worker-src 'self'; img-src 'self' data:; "
                "object-src 'none'; base-uri 'none'; form-action 'none'"
            )
        }.items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        # Existing auth-status and persistence API routes work unchanged.
        if self.path == "/api/health":
            if not self._begin(require_auth=False):
                return
            self._respond(200, {
                "status": "ready", "mode": "local_model",
                "authenticated": self.server.auth.authenticated(self._session_token()),
                "storage": "local_sqlite",
            })
            return
        super().do_GET()

    def do_POST(self):
        if self.path != "/api/classify":
            super().do_POST()
            return
        if not self._begin(write=True):
            return
        if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() not in AUDIO_MIMES:
            self._respond(415, {"error": "Expected WAV audio"})
            return
        try:
            length = int(self.headers.get("Content-Length", ""))
        except (TypeError, ValueError):
            self._respond(411, {"error": "Content-Length required"})
            return
        if not 44 <= length <= MAX_AUDIO:
            self._respond(413, {"error": "Audio must be bounded WAV PCM16"})
            return
        data = self.rfile.read(length)
        if len(data) != length:
            self._respond(400, {"error": "Incomplete audio upload"})
            return
        temp = None
        try:
            # Local disk temporary file exists only during processing and is
            # deleted even when the model fails. No database audio column.
            with tempfile.NamedTemporaryFile(mode="wb", suffix=".wav", prefix="abhayam-", delete=False) as out:
                temp = Path(out.name)
                out.write(data)
            with self.server.model_lock:
                results = recognize(temp, self.server.predictor)
            self._respond(200, {
                "mode": "local_model",
                "source": "uploaded_wav",
                "detections": [{"event": item.event, "score": item.score} for item in results],
                "warning": "Model scores are uncalibrated; not an emergency detection service.",
            })
        except AudioError:
            self._respond(422, {"error": "Invalid or unsupported WAV recording"})
        except Exception:
            self._respond(500, {"error": "Local model inference unavailable"})
        finally:
            if temp is not None:
                temp.unlink(missing_ok=True)


class UnifiedServer(APIServer):
    """The unified API is exclusively loopback and requires a real predictor."""

    def __init__(self, address: tuple[str, int], db: Database, password: str, predictor):
        if predictor is None:
            raise ValueError("A local pretrained model/predictor is required")
        self.predictor = predictor
        self.model_lock = Lock()
        super().__init__(address, db, password)
        # Instantiating APIServer installs APIHandler; assign unified handler
        # before serve_forever so all requests use the combined routes.
        self.RequestHandlerClass = UnifiedHandler


def main(argv=None):
    parser = argparse.ArgumentParser(description="ABHAYAM integrated localhost model + database server")
    parser.add_argument("--db", default="data/abhayam.sqlite3")
    parser.add_argument("--model-dir", required=True, help="Previously installed local YAMNet SavedModel")
    parser.add_argument("--port", type=int, default=8766)
    args = parser.parse_args(argv)
    if not 1024 <= args.port <= 65535:
        parser.error("Port must be from 1024 to 65535")
    password = os.environ.get("ABHAYAM_LOCAL_PASSWORD")
    if not password:
        parser.error("Set ABHAYAM_LOCAL_PASSWORD before running")
    predictor = LocalYAMNet(args.model_dir)  # Never silently simulate inference.
    db = Database(args.db)
    with UnifiedServer(("127.0.0.1", args.port), db, password, predictor) as server:
        print(f"ABHAYAM authenticated local sound model: http://127.0.0.1:{args.port}", flush=True)
        print("Audio requires explicit selection/microphone consent and is not retained.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
