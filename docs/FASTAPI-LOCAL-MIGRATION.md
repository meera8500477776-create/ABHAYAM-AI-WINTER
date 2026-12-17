# ABHAYAM AI — FastAPI local data migration

This milestone reuses the **existing Phase 2 SQLite database** and session code,
but exposes it using typed FastAPI routes under `services/api/local.py`.
No DynamoDB, Amazon Bedrock, Transcribe, WebSockets, or cloud deployment is claimed.

## Start locally (Python 3.11)

Set a strong 12+ character local password in your environment, then:

```bash
python -m pip install -r services/api/requirements-dev.txt
python -m pytest -q services/api/tests backend/phase2/tests
ABHAYAM_LOCAL_PASSWORD='your-own-long-private-password' ABHAYAM_DB_PATH=data/abhayam.sqlite3 uvicorn services.api.local:app --host 127.0.0.1 --port 8767
```

Windows PowerShell:

```powershell
$env:ABHAYAM_LOCAL_PASSWORD = Read-Host "Choose local password"
$env:ABHAYAM_DB_PATH = "data/abhayam.sqlite3"
uvicorn services.api.local:app --host 127.0.0.1 --port 8767
```

Never put the password in the repository or public issue comments.
No password => sensitive APIs respond HTTP 503 and no SQLite database is created.
This prototype **must bind to loopback**, not 0.0.0.0.

## Migrated endpoint compatibility

| Endpoint | Authentication | Purpose |
| --- | --- | --- |
| GET /api/health | No | Architecture availability, not real AI |
| GET /api/v1/status | No | True F01–F05 readiness, cloud disconnected |
| GET /api/v1/auth/status | No, configured local password | Session state |
| POST /api/v1/auth/login | Password | Opaque HttpOnly SameSite=Strict session |
| POST /api/v1/auth/logout | Session | Revoke session |
| GET /api/v1/alerts?limit=30 | Session | Alert metadata only |
| POST /api/v1/alerts | Session | Explicitly write an alert |
| PATCH /api/v1/alerts/{id}/ack | Session | Acknowledge |
| DELETE /api/v1/alerts | Session | Delete |
| GET/PUT /api/v1/preferences | Session | Three opt-in accessibility settings |
| GET/PUT /api/v1/retention | Session | 1–365 day age retention |

The API does **not** automatically listen to the microphone or write alerts.
The FastAPI status endpoints do not read saved data. Existing database
migrations, 200-alert cap and retention logic are reused. Existing old HTTP
server remains independently available for the legacy dashboard; do not
start two servers against the same SQLite file while changing preferences
or retention without testing the desired concurrency model.

## Security constraints

- Loopback-only single-user password and 30-minute opaque sessions.
- No CORS; Host validation for protected routes; Origin/Host match for writes.
- Max 2 KiB JSON input and existing event/settings/retention validation.
- SameSite Strict + HttpOnly cookie. No Secure flag because this is local HTTP;
  do **not** expose this HTTP deployment on a public network.
- Rate-limited password attempts (5 failures, 60-second lockout).
- No raw audio, user names, contact info, location or passwords in SQLite.
- Protected responses are no-store. No AWS IAM/TLS/KMS controls have been
  installed or tested as part of this local migration.

## What's next

Connect React to this same-origin API for opt-in alert history, accessible
settings and sign-in; then build actual typed WebSockets and Transcribe/Bedrock
adapters. Before public deployment: redesign authentication with HTTPS,
managed identity, device/access separation and security review.
