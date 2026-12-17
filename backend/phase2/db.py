"""SQLite persistence for opt-in local alert history and accessibility preferences.

No audio files, names, location, contact information or credentials are stored.
"""
from __future__ import annotations

import json
import sqlite3
import time
import uuid
from pathlib import Path

EVENTS = frozenset({"fire_alarm", "smoke_alarm", "emergency_siren", "car_horn",
                    "doorbell", "knock", "baby_cry"})
SOURCES = frozenset({"simulation", "local_model"})
DEFAULT_SETTINGS = {"high_contrast": False, "large_text": False, "vibration": False}
MAX_HISTORY = 200


class InputError(ValueError):
    """An unsupported or malformed API input."""


def validate_alert(payload: object) -> dict:
    if not isinstance(payload, dict) or set(payload) != {"event", "score", "source"}:
        raise InputError("Expected event, score and source")
    event, score, source = payload["event"], payload["score"], payload["source"]
    if not isinstance(event, str) or event not in EVENTS:
        raise InputError("Unknown event")
    if not isinstance(source, str) or source not in SOURCES:
        raise InputError("Invalid event source")
    if isinstance(score, bool) or not isinstance(score, (int, float)) or not 0 <= score <= 1:
        raise InputError("Score must be between zero and one")
    if not __import__("math").isfinite(score):
        raise InputError("Score must be finite")
    return {"event": event, "score": round(float(score), 5), "source": source}


def validate_settings(payload: object) -> dict:
    if not isinstance(payload, dict) or set(payload) != set(DEFAULT_SETTINGS):
        raise InputError("Expected high_contrast, large_text and vibration")
    if any(type(payload[key]) is not bool for key in DEFAULT_SETTINGS):
        raise InputError("Settings must be booleans")
    return dict(payload)


class Database:
    def __init__(self, filename: str | Path):
        self.filename = str(filename)
        if self.filename != ":memory:":
            Path(self.filename).parent.mkdir(parents=True, exist_ok=True)
        self._init()

    def _connect(self):
        conn = sqlite3.connect(self.filename, timeout=5)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA busy_timeout=5000")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def _init(self):
        with self._connect() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS alerts (
                    id TEXT PRIMARY KEY,
                    event TEXT NOT NULL,
                    score REAL NOT NULL,
                    source TEXT NOT NULL,
                    created_at INTEGER NOT NULL,
                    acknowledged INTEGER NOT NULL DEFAULT 0
                );
                CREATE INDEX IF NOT EXISTS alerts_recent ON alerts(created_at DESC, id DESC);
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value INTEGER NOT NULL CHECK(value IN (0, 1))
                );
            """)
            for key, value in DEFAULT_SETTINGS.items():
                conn.execute("INSERT OR IGNORE INTO settings(key,value) VALUES (?,?)", (key, int(value)))

    @staticmethod
    def _item(row):
        return {
            "id": row["id"], "event": row["event"], "score": row["score"],
            "source": row["source"], "created_at": row["created_at"],
            "acknowledged": bool(row["acknowledged"]),
        }

    def add_alert(self, payload: object) -> dict:
        item = validate_alert(payload)
        item.update({"id": str(uuid.uuid4()), "created_at": int(time.time()), "acknowledged": False})
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO alerts(id,event,score,source,created_at,acknowledged) VALUES (?,?,?,?,?,0)",
                (item["id"], item["event"], item["score"], item["source"], item["created_at"]),
            )
            conn.execute(
                "DELETE FROM alerts WHERE id NOT IN "
                "(SELECT id FROM alerts ORDER BY created_at DESC, id DESC LIMIT ?)",
                (MAX_HISTORY,),
            )
        return item

    def alerts(self, limit: int = 30) -> list[dict]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise InputError("Limit must be from 1 to 100")
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM alerts ORDER BY created_at DESC, id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [self._item(row) for row in rows]

    def acknowledge(self, alert_id: str) -> dict | None:
        try:
            parsed = str(uuid.UUID(alert_id))
        except (ValueError, TypeError, AttributeError) as exc:
            raise InputError("Invalid alert identifier") from exc
        with self._connect() as conn:
            conn.execute("UPDATE alerts SET acknowledged=1 WHERE id=?", (parsed,))
            row = conn.execute("SELECT * FROM alerts WHERE id=?", (parsed,)).fetchone()
        return self._item(row) if row else None

    def delete_alerts(self) -> int:
        with self._connect() as conn:
            count = conn.execute("SELECT COUNT(*) FROM alerts").fetchone()[0]
            conn.execute("DELETE FROM alerts")
        return count

    def settings(self) -> dict:
        with self._connect() as conn:
            rows = conn.execute("SELECT key,value FROM settings").fetchall()
        return {row["key"]: bool(row["value"]) for row in rows}

    def save_settings(self, payload: object) -> dict:
        settings = validate_settings(payload)
        with self._connect() as conn:
            for key, value in settings.items():
                conn.execute("UPDATE settings SET value=? WHERE key=?", (int(value), key))
        return settings
