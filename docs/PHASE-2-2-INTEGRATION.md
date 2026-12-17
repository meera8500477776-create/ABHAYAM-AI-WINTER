# Phase 2.2 — Opt-in local persistence on one origin

Phase 2.2 connects the existing accessible dashboard to the Phase 2 SQLite API. **The dashboard does not automatically persist any alert or preference.**

## Start locally

From the project root on a trusted machine:

```bash
python -m backend.phase2.api --db data/abhayam.sqlite3 --port 8766
```

Open **http://127.0.0.1:8766/** (same-origin dashboard and API). Python 3.11+ is required; no packages are needed to run this server.

Try the simulator buttons. No alert is saved until you enable **Save future alerts to this computer**. You may then explicitly choose **Restore saved alerts**, which replaces the current in-memory history with the newest 30 stored entries. **Delete saved alerts** removes all stored events from SQLite; clearing session history separately does not delete saved data.

A separate checkbox enables saving accessibility preference changes. **Restore saved preferences** explicitly loads the existing SQLite booleans and applies them to the dashboard. Neither opt-in survives a browser refresh; users must choose again. Disabling an opt-in stops future saves but does not erase existing records.

## Scope and safety

- Only local alert names, scores, claimed source labels, timestamps, acknowledgement and three preference booleans are stored. No raw microphone recordings, contacts or location.
- This Phase 2 SQLite server is **storage-only**. It disables microphone and WAV classification controls. Real local YAMNet is not connected to this server.
- The previous POC-10 simulation launcher remains simulation-only; its storage controls are disabled. The POC-07 local model server remains a separate mode; opt-in saving is not available there until a future single-gateway integration.
- No user accounts, authentication or TLS: localhost-only, **not for public deployment or use by multiple untrusted users**. Other local software can access this API.
- In-flight saves may complete after a user has disabled saving; disabling opt-in affects newly generated alerts, while **Delete saved alerts** is used to remove previously stored records.
- Future work: authenticate users if multiuser use is required, unify model/storage gateways, migrations, reliable async write queues, deletion and retention policy and real-world accessibility audits.

## Test

```bash
python -m pip install 'pytest>=8,<10'
python -m pytest -q backend/phase2/tests
node --test web/poc06/tests/*.test.js
```
