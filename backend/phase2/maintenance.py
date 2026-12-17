"""Offline SQLite backup and safe restore into a NEW destination only.

Backups contain locally stored alert metadata and preferences; treat as private.
Do not restore while a backend process is using the destination database.
"""
from __future__ import annotations

import argparse
from contextlib import closing
import os
import sqlite3
import tempfile
from pathlib import Path

from .migrations import CURRENT_VERSION, MigrationError, migrate


class BackupError(RuntimeError):
    pass


def _verify(database: Path) -> None:
    try:
        with closing(sqlite3.connect(f"file:{database}?mode=ro", uri=True)) as conn:
            if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise BackupError("SQLite integrity check failed")
            version = conn.execute("PRAGMA user_version").fetchone()[0]
            if version > CURRENT_VERSION:
                raise BackupError("Backup schema is newer than this application")
            tables = {row[0] for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )}
            if not {"alerts", "settings"}.issubset(tables):
                raise BackupError("Backup does not contain the expected ABHAYAM schema")
    except sqlite3.Error as exc:
        raise BackupError("Invalid or unreadable SQLite backup") from exc


def backup(source: str | Path, destination: str | Path) -> Path:
    src, dest = Path(source), Path(destination)
    if not src.is_file() or src.is_symlink():
        raise BackupError("Source database must be an existing regular file")
    if dest.exists() or dest.is_symlink():
        raise BackupError("Backup destination already exists; will not overwrite it")
    if not dest.parent.is_dir():
        raise BackupError("Backup directory does not exist")
    _verify(src)
    fd, scratch = tempfile.mkstemp(prefix=".abhayam-backup-", suffix=".sqlite3", dir=dest.parent)
    temp = Path(scratch)
    try:
        os.chmod(temp, 0o600)
        os.close(fd)
        with closing(sqlite3.connect(f"file:{src}?mode=ro", uri=True)) as origin:
            with closing(sqlite3.connect(temp)) as target:
                origin.backup(target)
        _verify(temp)
        if dest.exists():
            raise BackupError("Backup destination appeared while copying")
        temp.replace(dest)
        return dest
    except Exception:
        temp.unlink(missing_ok=True)
        raise


def restore(source: str | Path, destination: str | Path) -> Path:
    """Restore only to a NEW path. Never clobber a running/old DB."""
    src, dest = Path(source), Path(destination)
    if not src.is_file() or src.is_symlink():
        raise BackupError("Backup file must be an existing regular file")
    if dest.exists() or dest.is_symlink():
        raise BackupError("Restore target already exists; will not overwrite data")
    if not dest.parent.is_dir():
        raise BackupError("Restore destination directory does not exist")
    _verify(src)
    fd, scratch = tempfile.mkstemp(prefix=".abhayam-restore-", suffix=".sqlite3", dir=dest.parent)
    temp = Path(scratch)
    try:
        os.chmod(temp, 0o600)
        os.close(fd)
        with closing(sqlite3.connect(f"file:{src}?mode=ro", uri=True)) as origin:
            with closing(sqlite3.connect(temp)) as target:
                origin.backup(target)
        with closing(sqlite3.connect(temp)) as target:
            migrate(target)  # Validate and upgrade a legacy backup in the copied file only.
        _verify(temp)
        if dest.exists():
            raise BackupError("Restore target appeared while copying")
        temp.replace(dest)
        return dest
    except Exception:
        temp.unlink(missing_ok=True)
        raise


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="ABHAYAM offline SQLite backup and restore")
    actions = parser.add_subparsers(dest="operation", required=True)
    for name in ("backup", "restore"):
        action = actions.add_parser(name)
        action.add_argument("source")
        action.add_argument("destination")
    args = parser.parse_args(argv)
    try:
        output = backup(args.source, args.destination) if args.operation == "backup" else restore(args.source, args.destination)
    except (BackupError, MigrationError, OSError) as exc:
        parser.error(str(exc))
    print(f"Completed {args.operation} to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
