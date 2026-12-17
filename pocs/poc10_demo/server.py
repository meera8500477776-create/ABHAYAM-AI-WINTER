"""Start a safe, zero-model, simulation-only hackathon dashboard.

Use this for predictable judging/demo without installing TensorFlow, AWS or
using a microphone. Classification endpoints never synthesize fake detections.
"""
from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

WEB_ROOT = Path(__file__).resolve().parents[2] / "web" / "poc06"
ASSETS = {
    "/": "index.html", "/index.html": "index.html",
    "/app.js": "app.js", "/history-filters.js": "history-filters.js", "/alerts.js": "alerts.js",
    "/live.js": "live.js", "/connection.js": "connection.js", "/persistence.js": "persistence.js",
    "/microphone.js": "microphone.js", "/mic-worklet.js": "mic-worklet.js",
    "/styles.css": "styles.css", "/demo-mode.js": "demo-mode.js", "/auth-ui.js": "auth-ui.js", "/onboarding.js": "onboarding.js", "/personalization.js": "personalization.js", "/feature-access.js": "feature-access.js",
}
MIME = {".html": "text/html; charset=utf-8",
        ".js": "text/javascript; charset=utf-8",
        ".css": "text/css; charset=utf-8"}


class DemoHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _reply(self, status: int, content: bytes, mime: str):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Permissions-Policy", "microphone=(), camera=(), geolocation=()")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; script-src 'self'; style-src 'self'; "
                         "connect-src 'self'; img-src 'self' data:; object-src 'none'; "
                         "base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(content)

    def _json(self, status: int, obj: dict):
        self._reply(status, json.dumps(obj).encode(), "application/json; charset=utf-8")

    def _trusted_host(self) -> bool:
        return self.headers.get("Host") in {
            f"127.0.0.1:{self.server.server_port}",
            f"localhost:{self.server.server_port}",
        }

    def do_GET(self):
        if not self._trusted_host():
            self._json(403, {"error": "Untrusted host"})
            return
        if self.path == "/api/health":
            self._json(200, {"status": "demo", "mode": "simulation_only"})
            return
        if "?" in self.path or "#" in self.path:
            self._json(404, {"error": "Not found"})
            return
        asset_name = ASSETS.get(urlsplit(self.path).path)
        if asset_name is None:
            self._json(404, {"error": "Not found"})
            return
        try:
            content = (WEB_ROOT / asset_name).read_bytes()
        except OSError:
            self._json(500, {"error": "Demo asset unavailable"})
            return
        if asset_name == "index.html":
            # Add explicit mode UI only on this simulation server.
            content = content.replace(
                b'</head>',
                b'<script type="module" src="./demo-mode.js"></script></head>',
            )
        self._reply(200, content, MIME[Path(asset_name).suffix])

    def do_POST(self):
        if not self._trusted_host():
            self._json(403, {"error": "Untrusted host"})
            return
        self._json(503, {"error": "This server is simulation-only. Real classification is disabled."})


class DemoHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address: tuple[str, int]):
        if address[0] != "127.0.0.1":
            raise ValueError("Demo must bind to 127.0.0.1")
        super().__init__(address, DemoHandler)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ABHAYAM POC-10 offline demonstration")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args(argv)
    if not 1024 <= args.port <= 65535:
        parser.error("Port must be between 1024 and 65535")
    with DemoHTTPServer(("127.0.0.1", args.port)) as server:
        print(f"ABHAYAM AI simulation-only dashboard: http://127.0.0.1:{args.port}", flush=True)
        print("No model, microphone capture or cloud connection is enabled in demo mode.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
