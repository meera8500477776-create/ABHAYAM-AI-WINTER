# Phase 2.5 — Combined local backend / browser / AI model

This milestone connects local authentication, SQLite alert history, consent-based browser audio capture, and optional local YAMNet inference behind **one localhost origin**.

## Two different supported modes

### Safe, no-model dashboard
For simulation and password-protected SQLite storage only, use the existing Phase 2 server. This has **no real sound detection**.

```powershell
$env:ABHAYAM_LOCAL_PASSWORD = Read-Host "Enter strong local password"
python -m backend.phase2.api --db data/abhayam.sqlite3 --port 8766
```

### Optional real-model integrated dashboard
Requires locally installed, compatible TensorFlow and tensorflow-hub plus a verified YAMNet SavedModel directory. The model is not bundled with the repository and is not automatically downloaded.

```powershell
$env:ABHAYAM_LOCAL_PASSWORD = Read-Host "Enter strong local password"
python -m pip install -r pocs/poc05_sound_recognition/requirements.txt
# Install compatible TensorFlow / tensorflow-hub separately
python -m backend.phase2.unified --db data/abhayam.sqlite3 --model-dir C:\path\to\yamnet-model --port 8766
```

Open **http://127.0.0.1:8766/**. Sign in before selecting a WAV recording or starting the microphone. Browser microphone access must be explicitly granted; file upload is user-initiated. The server validates bounded WAV and runs the real local model.

Model inference by itself **never saves any alert**. The user must separately opt in to saving future alert metadata in the dashboard. Accessibility preferences have an independent opt-in. Audio bytes are temporarily written for decoding and then deleted after inference, even on errors. OS storage artifacts outside the Python process are not guaranteed securely erased.

## Integrated API

- GET /api/health: `status=ready, mode=local_model` with session and storage indicators, when running this model-enabled server.
- POST /api/classify: requires a valid local session, matching same-origin or no Origin header, audio/wav, 16 kHz mono PCM16, .975–10 seconds.
- GET/POST/PATCH/DELETE /api/v1/alerts: existing authenticated SQLite alert API.
- GET/PUT /api/v1/preferences and /api/v1/retention: existing authenticated preference/retention routes.
- /api/v1/auth/login, logout and status remain on the same origin.

## What automated testing does and doesn't establish

GitHub Actions runs Python tests for backend, migrations, authentication and end-to-end HTTP classification using an **injected fake model**, plus browser unit tests. It cannot verify physical microphones, screen readers, real pretrained YAMNet performance, alert accuracy, device vibration or emergency readiness.

The API remains limited to one user on **127.0.0.1** with an environment-supplied local password. **Never expose this process to the internet or shared untrusted devices.** This is not a certified emergency or safety system.

## Next phases

Phase 2.5 completes the initial local-backend engineering track. Future phases should focus on full accessibility design, real-model evaluation, more intelligent assistance, user-centered safety analysis and deployment architecture. Existing stacked PRs #1–#14 still need review/merge in dependency order.
