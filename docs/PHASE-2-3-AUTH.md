# Phase 2.3 — Protected local alert history

This milestone adds **single-user local password authentication** to the Phase 2 SQLite server. The earlier open /api/v1/alerts and /api/v1/preferences endpoints now require a valid signed-in session.

## Start the authenticated backend

Use a password containing at least 12 characters. Do not commit the password into GitHub or use an insecure example password.

**Windows PowerShell:**

```powershell
$env:ABHAYAM_LOCAL_PASSWORD = Read-Host "Choose a long ABHAYAM local password"
python -m backend.phase2.api --db data/abhayam.sqlite3 --port 8766
```

**macOS / Linux:**

```bash
read -r -s -p "ABHAYAM local password: " ABHAYAM_LOCAL_PASSWORD
echo
export ABHAYAM_LOCAL_PASSWORD
python -m backend.phase2.api --db data/abhayam.sqlite3 --port 8766
```

Open **http://127.0.0.1:8766/**. Sign in using the local password before enabling alert-history or preference saving. Click **Sign out** when finished.

## Security design

- Password is read from an **environment variable**. It is not stored in the repository or saved in SQLite.
- PBKDF2-HMAC-SHA256 with an ephemeral random salt is used to verify password attempts.
- A random opaque session token is stored only as SHA-256 in server memory and sent in an HttpOnly, SameSite=Strict cookie.
- Sessions expire after 30 minutes; logout revokes the current session. They also disappear when the server restarts.
- Five incorrect attempts temporarily block new logins for one minute. The local server is limited to the loopback interface; hostile Host headers and cross-origin writes are rejected.
- Alerts and preference routes return HTTP 401 when signed out. Static interface assets and auth status remain accessible for sign-in.
- Passwords and raw audio are never added to the SQLite schema.

**Important limitations:** loopback HTTP cookies cannot use production HTTPS-only security assumptions. Any local process on the user's computer can still connect to loopback, and other locally installed software may access their session if the device is compromised. This is a **single-user prototype**, not multiuser or internet-ready access control. There is no email sign-in, password reset, shared account database, identity verification or roles. Public deployment would require HTTPS, a managed identity architecture, CSRF hardening, audit logs and security review.

## Verify

```bash
python -m pip install 'pytest>=8,<10'
python -m pytest -q backend/phase2/tests
node --test web/poc06/tests/*.test.js
```

Next sub-phase: Phase 2.4 database migrations, retention controls and concurrency/recovery tests. Previous pull requests remain stacked and unmerged.
