"""Local single-user password authentication with short-lived opaque sessions.

This guards data on a trusted *single-user loopback device*. It is not a
public or multi-tenant identity service.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
import threading
import time
from http.cookies import SimpleCookie

SESSION_SECONDS = 30 * 60
COOKIE_NAME = "abhayam_session"
MAX_LOGIN_FAILURES = 5
LOCKOUT_SECONDS = 60


class AuthError(ValueError):
    """Credentials are unsuitable for the local authentication service."""


class LocalAuth:
    def __init__(self, password: str, *, clock=None):
        if not isinstance(password, str) or not 12 <= len(password) <= 256:
            raise AuthError("Set ABHAYAM_LOCAL_PASSWORD to a strong 12–256 character password")
        self._clock = clock or time.monotonic
        self._salt = secrets.token_bytes(16)
        self._digest = self._hash(password)
        self._sessions = {}  # sha256(cookie token) -> expires_at
        self._failures = 0
        self._locked_until = 0.0
        self._lock = threading.Lock()

    def _hash(self, candidate: str) -> bytes:
        return hashlib.pbkdf2_hmac("sha256", candidate.encode("utf-8"),
                                  self._salt, 260_000)

    def login(self, password: str) -> str | None:
        # Rate limit covers every request to this loopback-only single-user API.
        if not isinstance(password, str) or len(password) > 256:
            return None
        with self._lock:
            now = self._clock()
            if now < self._locked_until:
                return None
            good = hmac.compare_digest(self._hash(password), self._digest)
            if not good:
                self._failures += 1
                if self._failures >= MAX_LOGIN_FAILURES:
                    self._locked_until = now + LOCKOUT_SECONDS
                    self._failures = 0
                return None
            self._failures = 0
            token = secrets.token_urlsafe(32)
            self._sessions[hashlib.sha256(token.encode()).digest()] = now + SESSION_SECONDS
            # Avoid retaining expired sessions indefinitely in a long-running demo.
            if len(self._sessions) > 100:
                self._sessions = {key: expiry for key, expiry in self._sessions.items() if expiry > now}
            return token

    def authenticated(self, token: str | None) -> bool:
        if not token or len(token) > 150:
            return False
        key = hashlib.sha256(token.encode()).digest()
        with self._lock:
            now = self._clock()
            expiry = self._sessions.get(key, 0)
            if expiry <= now:
                self._sessions.pop(key, None)
                return False
            return True

    def logout(self, token: str | None) -> None:
        if token:
            with self._lock:
                self._sessions.pop(hashlib.sha256(token.encode()).digest(), None)

    def cookie_token(self, cookie_header: str | None) -> str | None:
        if not cookie_header or len(cookie_header) > 4096:
            return None
        try:
            cookies = SimpleCookie()
            cookies.load(cookie_header)
            return cookies[COOKIE_NAME].value if COOKIE_NAME in cookies else None
        except Exception:
            return None


def session_cookie(token: str) -> str:
    # HttpOnly prevents direct browser JS token reads; SameSite and Origin
    # checks reduce CSRF. Secure is omitted because this server only supports
    # loopback HTTP (never expose it on a network).
    return f"{COOKIE_NAME}={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age={SESSION_SECONDS}"


def clear_cookie() -> str:
    return f"{COOKIE_NAME}=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0"
