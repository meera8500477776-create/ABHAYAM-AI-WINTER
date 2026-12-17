"""Local-only Phase 2 JSON API for alert history and accessibility preferences.

No user authentication: intentionally loopback-only, suitable for one person's
local prototype. Do not expose on a public network or use as multiuser backend.
"""
from __future__ import annotations

import argparse
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .db import Database, InputError
from .auth import LocalAuth, session_cookie, clear_cookie

MAX_REQUEST_BYTES = 2048
WEB_ROOT = Path(__file__).resolve().parents[2] / "web" / "poc06"
ASSETS = {
    "/": "index.html", "/index.html": "index.html",
    "/styles.css": "styles.css", "/app.js": "app.js", "/history-filters.js": "history-filters.js",
    "/alerts.js": "alerts.js", "/live.js": "live.js",
    "/connection.js": "connection.js", "/microphone.js": "microphone.js",
    "/mic-worklet.js": "mic-worklet.js", "/persistence.js": "persistence.js", "/backend-mode.js": "backend-mode.js", "/auth-ui.js": "auth-ui.js", "/onboarding.js": "onboarding.js", "/personalization.js": "personalization.js", "/feature-access.js": "feature-access.js",
}
MIME = {".html": "text/html; charset=utf-8",
        ".js": "text/javascript; charset=utf-8",
        ".css": "text/css; charset=utf-8"}


class APIHandler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def _respond(self, code: int, value: dict | list):
        data = json.dumps(value, separators=(",", ":")).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        if getattr(self, "_response_cookie", None):
            self.send_header("Set-Cookie", self._response_cookie)
            self._response_cookie = None
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Content-Security-Policy", "default-src 'none'")
        self.end_headers()
        self.wfile.write(data)

    def _serve_asset(self, path: str) -> bool:
        """Serve only the allowlisted dashboard assets over this same origin."""
        filename = ASSETS.get(path)
        if filename is None:
            return False
        try:
            body = (WEB_ROOT / filename).read_bytes()
            if filename == "index.html":
                body = body.replace(b"</head>", b'<script type="module" src="./backend-mode.js"></script></head>')
        except OSError:
            self._respond(500, {"error": "Dashboard asset unavailable"})
            return True
        self.send_response(200)
        self.send_header("Content-Type", MIME[Path(filename).suffix])
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Permissions-Policy", "microphone=(), camera=(), geolocation=()")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; script-src 'self'; style-src 'self'; "
                         "connect-src 'self'; img-src 'self' data:; object-src 'none'; "
                         "base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)
        return True

    def _trusted_host(self):
        return self.headers.get("Host", "") in {
            f"127.0.0.1:{self.server.server_port}",
            f"localhost:{self.server.server_port}",
        }

    def _origin_ok(self):
        # Browsers send Origin on cross-origin writes. Local command-line
        # clients typically omit it; Host binding prevents DNS rebinding.
        origin = self.headers.get("Origin")
        if not origin:
            return True
        parsed = urlsplit(origin)
        return parsed.scheme == "http" and parsed.netloc == self.headers.get("Host") and not parsed.path and not parsed.query and not parsed.fragment

    def _session_token(self):
        return self.server.auth.cookie_token(self.headers.get("Cookie"))

    def _begin(self, write=False, require_auth=True):
        if not self._trusted_host():
            self._respond(403, {"error": "Untrusted host"})
            return False
        if write and not self._origin_ok():
            self._respond(403, {"error": "Cross-origin write denied"})
            return False
        if require_auth and not self.server.auth.authenticated(self._session_token()):
            self._respond(401, {"error": "Sign in to use saved data"})
            return False
        return True

    def _body(self):
        if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "application/json":
            raise InputError("Expected application/json")
        try:
            length = int(self.headers.get("Content-Length", ""))
        except (ValueError, TypeError) as exc:
            raise InputError("Content-Length required") from exc
        if not 2 <= length <= MAX_REQUEST_BYTES:
            raise InputError("JSON request size is invalid")
        raw = self.rfile.read(length)
        if len(raw) != length:
            raise InputError("Incomplete request")
        try:
            return json.loads(raw)
        except (UnicodeDecodeError, ValueError) as exc:
            raise InputError("Malformed JSON request") from exc

    def do_GET(self):
        if not self._begin(require_auth=False):
            return
        parts = urlsplit(self.path)
        if parts.path == "/api/v1/auth/status" and not parts.query:
            self._respond(200, {"authenticated": self.server.auth.authenticated(self._session_token())})
            return
        if not parts.query and not parts.fragment and self._serve_asset(parts.path):
            return
        if parts.path == "/health" and not parts.query:
            self._respond(200, {"status": "ok", "storage": "local_sqlite"})
            return
        if not self._begin():
            return
        if parts.path == "/api/v1/retention" and not parts.query:
            self._respond(200, {"days": self.server.db.get_retention_days()})
            return
        if parts.path == "/api/v1/preferences" and not parts.query:
            self._respond(200, self.server.db.settings())
            return
        if parts.path == "/api/v1/alerts":
            query = parse_qs(parts.query, strict_parsing=True) if parts.query else {}
            if set(query) - {"limit"} or len(query.get("limit", ["30"])) != 1:
                self._respond(400, {"error": "Invalid query"})
                return
            try:
                value = int(query.get("limit", ["30"])[0])
                data = self.server.db.alerts(value)
            except (ValueError, InputError):
                self._respond(400, {"error": "Limit must be from 1 to 100"})
                return
            self._respond(200, {"items": data})
            return
        self._respond(404, {"error": "Not found"})

    def do_POST(self):
        if self.path == "/api/v1/auth/login":
            if not self._begin(write=True, require_auth=False):
                return
            try:
                payload = self._body()
            except InputError:
                self._respond(400, {"error": "Invalid login request"})
                return
            if not isinstance(payload, dict) or set(payload) != {"password"}:
                self._respond(400, {"error": "Invalid login request"})
                return
            token = self.server.auth.login(payload["password"])
            if not token:
                self._respond(401, {"error": "Incorrect password or temporarily locked. Try again later."})
                return
            self._response_cookie = session_cookie(token)
            self._respond(200, {"authenticated": True})
            return
        if not self._begin(write=True):
            return
        if self.path == "/api/v1/auth/logout":
            self.server.auth.logout(self._session_token())
            self._response_cookie = clear_cookie()
            self._respond(200, {"authenticated": False})
            return
        if self.path != "/api/v1/alerts":
            self._respond(404, {"error": "Not found"})
            return
        try:
            result = self.server.db.add_alert(self._body())
        except InputError as exc:
            self._respond(400, {"error": str(exc)})
            return
        self._respond(201, result)

    def do_PUT(self):
        if not self._begin(write=True):
            return
        if self.path == "/api/v1/retention":
            try:
                payload = self._body()
                if not isinstance(payload, dict) or set(payload) != {"days"}:
                    raise InputError("Expected retention days")
                value = self.server.db.set_retention_days(payload["days"])
            except InputError as exc:
                self._respond(400, {"error": str(exc)})
                return
            self._respond(200, {"days": value})
            return
        if self.path != "/api/v1/preferences":
            self._respond(404, {"error": "Not found"})
            return
        try:
            settings = self.server.db.save_settings(self._body())
        except InputError as exc:
            self._respond(400, {"error": str(exc)})
            return
        self._respond(200, settings)

    def do_PATCH(self):
        if not self._begin(write=True):
            return
        parts = self.path.split("/")
        if len(parts) != 6 or parts[:4] != ["", "api", "v1", "alerts"] or parts[-1] != "ack":
            self._respond(404, {"error": "Not found"})
            return
        try:
            item = self.server.db.acknowledge(parts[4])
        except InputError as exc:
            self._respond(400, {"error": str(exc)})
            return
        self._respond(200, item) if item else self._respond(404, {"error": "Alert not found"})

    def do_DELETE(self):
        if not self._begin(write=True):
            return
        if self.path != "/api/v1/alerts":
            self._respond(404, {"error": "Not found"})
            return
        count = self.server.db.delete_alerts()
        self._respond(200, {"deleted": count})


class APIServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address: tuple[str, int], database: Database, password: str):
        if address[0] != "127.0.0.1":
            raise ValueError("Local prototype must bind only to 127.0.0.1")
        self.auth = LocalAuth(password)
        self.db = database
        super().__init__(address, APIHandler)


def main(argv=None):
    parser = argparse.ArgumentParser(description="ABHAYAM Phase 2 local backend")
    parser.add_argument("--db", default="data/abhayam.sqlite3")
    parser.add_argument("--port", type=int, default=8766)
    args = parser.parse_args(argv)
    if not 1024 <= args.port <= 65535:
        parser.error("Port must be 1024 to 65535")
    password = os.environ.get("ABHAYAM_LOCAL_PASSWORD")
    if not password:
        parser.error("Set ABHAYAM_LOCAL_PASSWORD before starting the protected backend")
    database = Database(Path(args.db))
    with APIServer(("127.0.0.1", args.port), database, password) as server:
        print(f"ABHAYAM local backend: http://127.0.0.1:{args.port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
