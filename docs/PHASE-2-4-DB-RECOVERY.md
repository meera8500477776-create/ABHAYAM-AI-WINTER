# Phase 2.4 — SQLite migrations, retention and recovery

Scope: **local single-user backend**. This milestone does not add cloud storage, real audio recognition, multiuser identity, or publicly hosted services.

## Schema migrations

On startup the SQLite database is migrated to schema version 2, using SQLite PRAGMA user_version. Existing Phase 2.1–2.3 unversioned databases with the recognized alerts/settings schema are upgraded while preserving alerts, acknowledgement states and accessibility preferences. Repeated startups are idempotent. Unknown/partial and future schemas are refused instead of being silently replaced. Make a backup before updating a database you care about.

## Retention

The default alert retention window is **30 days**, configurable **1–365 days**. The previous **maximum 200 alerts** still applies. Expired entries are removed when saving/reading alerts, during explicit cleanup, or when reducing the retention window. Preferences are not deleted by retention cleanup. Retention does not imply guaranteed secure erasure from storage media or OS backups.

After signing in, the local API supports:

- GET /api/v1/retention => {"days":30}
- PUT /api/v1/retention with JSON {"days":7} => {"days":7}

These require the same authenticated session and same-origin safeguards as other saved-data endpoints. The Phase 2.4 retention API does **not** add a new browser settings control; that UI is a later integration task.

## Backup and restore (offline, explicit)

Run commands from the repository root. Use files outside public/shared folders. SQLite backups can contain private alert metadata.

```bash
python -m backend.phase2.maintenance backup data/abhayam.sqlite3 data/private-backup.sqlite3
python -m backend.phase2.maintenance restore data/private-backup.sqlite3 data/restored.sqlite3
```

The backup command uses SQLite's online backup API, checks integrity, and refuses to overwrite an existing target. The restore command requires a **new destination**; it verifies the source and upgrades a copied legacy schema without touching the original. **Stop the application server before switching to a restored database.** Choose the restored DB path on the next server startup, rather than overwriting an in-use SQLite file. Avoid committing or sharing database backups.

## Known limitations

- This is **not** a tested disaster recovery program. There is no encrypted backup key management, offsite storage, automated scheduler, rotation, restore drill on real user devices or OS-level secure deletion.
- SQLite locking and concurrent inserts have automated tests, but high-load production performance is not established.
- Access control from Phase 2.3 remains local single-user only. Database files and backups should be protected with OS permissions and disk encryption where available.
- Full backend/model integration and real-device testing remain for Phase 2.5 and later phases.

## Test

```bash
python -m pip install 'pytest>=8,<10'
python -m pytest -q backend/phase2/tests
```
