# Phase 2 — Local Backend & SQLite Foundation

This is **Phase 2, first backend milestone**, not the whole phase. It adds an offline local HTTP JSON API with SQLite persistence for explicit alert events and accessibility preferences.

## Start

From the repository root, with Python 3.11+:

```bash
$env:ABHAYAM_LOCAL_PASSWORD = Read-Host "Choose a long local password"\npython -m backend.phase2.api --db data/abhayam.sqlite3 --port 8766
```

This listens **only on 127.0.0.1:8766**, and now requires local password sign-in before saved-data access. No cloud, AWS, login, microphone, network discovery, or external packages are needed. The DB is created automatically and should never be committed.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Local storage health |
| GET | `/api/v1/alerts?limit=30` | Recent stored alerts, max page size 100 |
| POST | `/api/v1/alerts` | Save a validated alert |
| PATCH | `/api/v1/alerts/{uuid}/ack` | Acknowledge |
| DELETE | `/api/v1/alerts` | Delete all alert history |
| GET | `/api/v1/preferences` | Read accessibility preferences |
| PUT | `/api/v1/preferences` | Save accessibility preferences |
| GET | `/api/v1/retention` | Read retention days (default 30) |
| PUT | `/api/v1/retention` | Set 1–365-day retention |

Example with curl:

```bash
curl http://127.0.0.1:8766/health
curl -X POST http://127.0.0.1:8766/api/v1/alerts -H "Content-Type: application/json" -d '{"event":"doorbell","score":0.92,"source":"simulation"}'
curl http://127.0.0.1:8766/api/v1/alerts
```

Valid event names: `fire_alarm`, `smoke_alarm`, `emergency_siren`, `car_horn`, `doorbell`, `knock`, `baby_cry`.

Allowed sources: `simulation` or `local_model`. The latter is merely a label supplied by a caller; **this API does not attest or verify that a real model produced the score.** Do not treat stored alerts as certified safety evidence.

## Privacy & current limits

- Stores only event label, score, caller-provided source, timestamp, acknowledgment, and three boolean accessibility preferences. No raw audio or user identities.
- Maximum 200 retained alerts; configurable 1–365-day age retention (default 30), with local delete-history endpoint.
- Cross-origin browser writes and untrusted Host headers are rejected. No CORS headers.
- **Local single-user password sessions exist; no multiuser accounts, TLS, role permissions or remote access.** Run only on your own trusted machine; any local process can access it.
- The dashboard and SQLite API are served from this same origin, with explicit saving consent and local password sign-in (Phase 2.2–2.3). A single sound-model/database gateway remains pending.
- SQLite storage is a proof-of-concept foundation; future work needs migrations, backups, encryption/key management if sensitive records are added, multiuser auth and retention settings.
- Not an emergency warning or dispatch system.

## Test

```bash
python -m pip install 'pytest>=8,<10'
python -m pytest -q backend/phase2/tests
```

Tests use temporary SQLite databases and a local ephemeral HTTP port.

See [Phase 2.4 migration and backup/restore runbook](../../docs/PHASE-2-4-DB-RECOVERY.md).
