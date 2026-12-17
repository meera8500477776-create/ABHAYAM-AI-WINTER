# ABHAYAM AI — original 2026 hackathon architecture realignment

This branch **does not replace or discard** the previous local prototype.
The existing `web/poc06`, `backend/phase2` and `pocs` remain available
while we migrate safely to the agreed target technology stack.

## Target architecture and status

| System | Target | Status of this branch |
| --- | --- | --- |
| Frontend | React, TypeScript, Tailwind CSS | New buildable scaffold under `apps/web`; user-facing features not migrated |
| Backend | FastAPI, Python | New explicit-status API under `services/api` |
| Real-time | Authenticated WebSockets | Not built |
| Captions | Amazon Transcribe streaming | Not built; earlier POC is a batch/mocked experiment |
| Sound intelligence | Real local YAMNet | Existing offline integration with fake-model CI; no real-model accuracy verification |
| Agentic brain | Amazon Bedrock with deterministic emergency overrides | Not built |
| Speech output | Amazon Polly | Earlier POC only; not connected to React |
| Translation | Amazon Translate | Not built |
| Gesture | MediaPipe with user permission | Not built |
| Storage | DynamoDB, encrypted S3 where needed | Not built; existing SQLite is local-only |
| Hosting | AWS Amplify or another appropriate AWS hosting solution | Not deployed |

### Feature priority

F01 live captions, F02 sound intelligence, F03 visual sound radar,
F04 agentic prioritization and F05 visual/haptic alerts come first.
F06–F12 are later milestones subject to the hackathon schedule.

### Implementation order

1. **Architecture baseline (this PR):** React/TS/Tailwind build, FastAPI contract, CI, accessibility-first visual shell and truthful status.
2. **FastAPI migration:** reproduce existing SQLite/auth/alert behavior behind typed FastAPI endpoints, with migration and regression tests. Preserve privacy-first controls.
3. **POC gaps:** test Bedrock, authenticated WebSocket streaming, DynamoDB and MediaPipe separately, with mocks clearly distinguished from live AWS evidence.
4. **Real speech and sound:** consent-first streaming speech, real-model YAMNet sound mapping, optional Polly and Translate, latency/accuracy benchmarks.
5. **Agentic safety:** rule-based emergency prioritization with Bedrock explanation separated from emergency decisions. Never represent model scores as certified alarms.
6. **User interface:** migrate the dashboard flows from `web/poc06` into route-based React pages; add radar, captions and safety centre before optional features.
7. **Cloud launch readiness:** IAM roles, scoped permissions, encryption, secrets, S3/DynamoDB retention, CloudWatch, AWS Budgets, incident handling and user privacy review.
8. **Real-device acceptance:** NVDA/TalkBack, microphones, supported vibrations, browser zoom, 320px layout, performance and safe exit.

### Local developer commands

Backend (from repo root):

```bash
python -m pip install -r services/api/requirements-dev.txt
python -m pytest -q services/api/tests
uvicorn services.api.main:app --host 127.0.0.1 --port 8767
```

Frontend (another terminal, from repo root):

```bash
cd apps/web
npm install
npm test
npm run dev
```

Visit http://127.0.0.1:5173/. Vite proxies /api to the loopback FastAPI server.
The API is not authenticated yet and serves only non-sensitive status metadata.
Do **not** port user alerts, credentials or microphone data into the public
status endpoint.

### AWS Well-Architected boundaries

This commit deploys no AWS infrastructure, invokes no Bedrock/Transcribe/
Polly services, and stores no user audio. It therefore proves **neither**
AWS deployment correctness nor IAM/encryption compliance. Before real
AWS tests, review credits, service availability and region, grant
least-privilege roles, set budgets, and avoid long-lived credentials.

See `docs/AWS-WELL-ARCHITECTED-ALIGNMENT.md`. The existing 20 PRs
remain stacked; merge only in reviewed dependency order.
