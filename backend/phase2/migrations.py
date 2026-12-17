"""Versioned, forward-only SQLite schema migration for local ABHAYAM data.

v1: alerts and accessibility preferences; v2: retention_days setting.
Supports upgrading pre-versioned Phase 2.1-2.3 SQLite files without data loss.
"""
from __future__ import annotations
import sqlite3

CURRENT_VERSION = 2
LEGACY_TABLES = {"alerts", "settings"}
RETENTION_MIN_DAYS = 1
RETENTION_MAX_DAYS = 365
DEFAULT_RETENTION_DAYS = 30


class MigrationError(RuntimeError):
    pass


def migrate(conn: sqlite3.Connection) -> int:
    """Idempotent schema migration; reject unsupported future or partial schemas."""
    # SQLite executescript commits transactions, so use individual statements.
    version = int(conn.execute("PRAGMA user_version").fetchone()[0])
    if version > CURRENT_VERSION:
        raise MigrationError(f"Database schema v{version} is newer than this app (v{CURRENT_VERSION})")
    existing = {row[0] for row in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
    )}
    if version == 0:
        if not existing:
            with conn:
                conn.execute("""CREATE TABLE alerts(
                    id TEXT PRIMARY KEY,
                    event TEXT NOT NULL,
                    score REAL NOT NULL,
                    source TEXT NOT NULL,
                    created_at INTEGER NOT NULL,
                    acknowledged INTEGER NOT NULL DEFAULT 0
                )""")
                conn.execute("CREATE INDEX alerts_recent ON alerts(created_at DESC, id DESC)")
                conn.execute("""CREATE TABLE settings(
                    key TEXT PRIMARY KEY,
                    value INTEGER NOT NULL CHECK(value IN (0, 1))
                )""")
                for key in ("high_contrast", "large_text", "vibration"):
                    conn.execute("INSERT INTO settings(key,value) VALUES (?,0)", (key,))
                conn.execute("PRAGMA user_version=1")
        elif existing == LEGACY_TABLES:
            columns = {row[1] for row in conn.execute("PRAGMA table_info(alerts)")}
            pref_columns = {row[1] for row in conn.execute("PRAGMA table_info(settings)")}
            if columns != {"id","event","score","source","created_at","acknowledged"} or pref_columns != {"key","value"}:
                raise MigrationError("Unknown unversioned schema; refusing to modify data")
            with conn:
                conn.execute("CREATE INDEX IF NOT EXISTS alerts_recent ON alerts(created_at DESC, id DESC)")
                for key in ("high_contrast", "large_text", "vibration"):
                    conn.execute("INSERT OR IGNORE INTO settings(key,value) VALUES (?,0)", (key,))
                conn.execute("PRAGMA user_version=1")
        else:
            raise MigrationError("Unknown or partial unversioned schema; refusing to modify data")
        version = 1
    if version == 1:
        # v2 adds an independent, strongly constrained retention configuration.
        if not LEGACY_TABLES.issubset(existing | {"alerts", "settings"}):
            raise MigrationError("Schema v1 is incomplete")
        with conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS retention_policy (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                days INTEGER NOT NULL CHECK(days BETWEEN 1 AND 365)
            )""")
            conn.execute("INSERT OR IGNORE INTO retention_policy(id,days) VALUES (1,?)", (DEFAULT_RETENTION_DAYS,))
            conn.execute("PRAGMA user_version=2")
    # Check schema, not just the version number.
    final_tables = {row[0] for row in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
    )}
    if not {"alerts","settings","retention_policy"}.issubset(final_tables):
        raise MigrationError("Database schema is incomplete")
    return CURRENT_VERSION
