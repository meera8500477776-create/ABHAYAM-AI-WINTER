"""FastAPI local-only migration of existing ABHAYAM SQLite and session APIs.

No public deployment, cloud identity, real sound recognition or AWS billing.
Existing Phase 2 storage format and behavior are intentionally reused.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse

from backend.phase2.auth import COOKIE_NAME, LocalAuth, SESSION_SECONDS
from backend.phase2.db import Database, InputError
from services.api.main import CAPABILITIES, Status

MAX_JSON_BYTES = 2048
LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1"})


def create_app(*, database_path: str | Path | None = None,
               password: str | None = None) -> FastAPI:
    """Create an isolated app instance, optionally with local single-user storage.

    No password => read-only architecture endpoints only, never open data.
    The server must be bound to 127.0.0.1 by its ASGI runner.
    """
    api = FastAPI(
        title="ABHAYAM AI",
        version="0.2.0",
        description="Local-only prototype. AWS services are not yet connected.",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    api.state.auth = LocalAuth(password) if password else None
    api.state.db = Database(database_path or "data/abhayam.sqlite3") if password else None

    @api.middleware("http")
    async def security(request: Request, call_next):
        # Framework docs and unconfigured status may be reachable by test clients;
        # all sensitive paths enforce loopback Host and same-origin write requests.
        sensitive = request.url.path.startswith("/api/v1/auth/") or (
            request.url.path.startswith("/api/v1/") and request.url.path != "/api/v1/status"
        )
        if sensitive:
            if request.url.hostname not in LOCAL_HOSTS:
                return JSONResponse({"error": "Untrusted host"}, status_code=403)
            if request.method not in {"GET", "HEAD"}:
                origin = request.headers.get("origin")
                # A same-origin browser sends Origin. CLIs often omit it.
                if origin and origin != f"{request.url.scheme}://{request.headers.get('host', '')}":
                    return JSONResponse({"error": "Cross-origin write denied"}, status_code=403)
            if api.state.auth is None:
                return JSONResponse({"error": "Local password not configured"}, status_code=503)
        response = await call_next(request)
        if sensitive:
            response.headers["Cache-Control"] = "no-store"
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
        return response

    def require_session(request: Request) -> None:
        auth: LocalAuth = api.state.auth
        if not auth.authenticated(auth.cookie_token(request.headers.get("cookie"))):
            raise HTTPException(status_code=401, detail="Sign in to use saved data")

    def local_db() -> Database:
        return api.state.db

    async def body(request: Request) -> Any:
        if request.headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/json":
            raise HTTPException(status_code=400, detail="Expected application/json")
        try:
            length = int(request.headers.get("content-length", ""))
        except (ValueError, TypeError) as exc:
            raise HTTPException(status_code=400, detail="Content-Length required") from exc
        if not 2 <= length <= MAX_JSON_BYTES:
            raise HTTPException(status_code=413, detail="JSON request size is invalid")
        raw = await request.body()
        if len(raw) != length or len(raw) > MAX_JSON_BYTES:
            raise HTTPException(status_code=400, detail="Invalid JSON body length")
        try:
            return json.loads(raw)
        except (UnicodeDecodeError, ValueError) as exc:
            raise HTTPException(status_code=400, detail="Malformed JSON request") from exc

    @api.exception_handler(InputError)
    async def invalid_input(_request: Request, error: InputError):
        return JSONResponse({"error": str(error)}, status_code=400)

    @api.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "mode": "architecture_scaffold"}

    @api.get("/api/v1/status", response_model=Status)
    def status() -> Status:
        return Status(application="ABHAYAM AI", phase="fastapi_local_migration",
                      ai_connected=False, cloud_connected=False,
                      capabilities=CAPABILITIES)

    @api.get("/api/v1/auth/status")
    def auth_status(request: Request):
        auth: LocalAuth = api.state.auth
        return {"authenticated": auth.authenticated(auth.cookie_token(request.headers.get("cookie")))}

    @api.post("/api/v1/auth/login")
    async def login(request: Request, response: Response):
        value = await body(request)
        if not isinstance(value, dict) or set(value) != {"password"}:
            raise HTTPException(status_code=400, detail="Invalid login request")
        auth: LocalAuth = api.state.auth
        token = auth.login(value["password"])
        if token is None:
            raise HTTPException(status_code=401, detail="Incorrect password or temporarily locked. Try again later.")
        response.set_cookie(
            COOKIE_NAME, token, max_age=SESSION_SECONDS, httponly=True,
            secure=False, samesite="strict", path="/",
        )
        return {"authenticated": True}

    @api.post("/api/v1/auth/logout")
    def logout(request: Request, response: Response):
        require_session(request)
        auth: LocalAuth = api.state.auth
        auth.logout(auth.cookie_token(request.headers.get("cookie")))
        response.delete_cookie(COOKIE_NAME, path="/", httponly=True, samesite="strict")
        return {"authenticated": False}

    @api.get("/api/v1/alerts")
    def alerts(request: Request, limit: str = "30"):
        require_session(request)
        try:
            # Reject float, booleans, leading whitespace, etc. as old service does.
            parsed = int(limit)
        except (ValueError, TypeError) as exc:
            raise InputError("Limit must be from 1 to 100") from exc
        return {"items": local_db().alerts(parsed)}

    @api.post("/api/v1/alerts", status_code=201)
    async def create_alert(request: Request):
        require_session(request)
        return local_db().add_alert(await body(request))

    @api.patch("/api/v1/alerts/{alert_id}/ack")
    def acknowledge(request: Request, alert_id: str):
        require_session(request)
        result = local_db().acknowledge(alert_id)
        if result is None:
            raise HTTPException(status_code=404, detail="Alert not found")
        return result

    @api.delete("/api/v1/alerts")
    def delete_alerts(request: Request):
        require_session(request)
        return {"deleted": local_db().delete_alerts()}

    @api.get("/api/v1/preferences")
    def preferences(request: Request):
        require_session(request)
        return local_db().settings()

    @api.put("/api/v1/preferences")
    async def update_preferences(request: Request):
        require_session(request)
        return local_db().save_settings(await body(request))

    @api.get("/api/v1/retention")
    def retention(request: Request):
        require_session(request)
        return {"days": local_db().get_retention_days()}

    @api.put("/api/v1/retention")
    async def update_retention(request: Request):
        require_session(request)
        value = await body(request)
        if not isinstance(value, dict) or set(value) != {"days"}:
            raise InputError("Expected retention days")
        return {"days": local_db().set_retention_days(value["days"])}

    return api


# Import-time app is safe without a password: no protected data routes work.
app = create_app(password=os.environ.get("ABHAYAM_LOCAL_PASSWORD"),
                 database_path=os.environ.get("ABHAYAM_DB_PATH"))
