# ABHAYAM AI — Phase 2: Backend & Database

Phase 1 POCs #1–#10 and Phase 2 backend milestones are developed as stacked feature branches; all pull requests require review before merging into main.

## Phase 2 sub-milestones

1. **2.1 Local backend and persistence (implemented):** SQLite schema for safe alert metadata + accessibility settings; explicit localhost-only JSON API; security validation; automated integration tests.
2. **2.2 Dashboard opt-in SQLite integration (implemented):** Serve the accessible simulator and local SQLite alert/settings API on the same localhost origin. Separate opt-ins, explicit restore and delete controls. Phase 2.5 optionally unifies YAMNet and SQLite behind one server.
3. **2.3 Local single-user authentication (implemented):** Password from environment; PBKDF2 verification, expiring opaque sessions, login/logout, rate limits and protected saved-data API. Not a multiuser cloud account system.
4. **2.4 Database evolution (implemented):** versioned SQLite migrations for legacy schema, configurable 1–365-day retention with 200-row cap, offline backup/restore without overwrite, and concurrent-write tests. API pagination remains limited to recent records.
5. **2.5 Unified local backend (implemented):** optional pretrained YAMNet inference and protected SQLite storage share one localhost origin, with opt-in audio capture and opt-in saved alerts, fake-model HTTP integration tests and CI. Production observability, real-model accuracy and device testing remain pending.

## Verified versus pending

- Phase 2.1–2.5: Python/SQLite/API, migration, authentication, model-adapter and browser-client logic tests are run by GitHub Actions. See each run for actual results.
- Real pretrained YAMNet recognition accuracy, AWS STT/TTS, microphone hardware, device haptics and assistive-technology usability have **not** been tested end-to-end in this milestone.
- No cloud hosting or production user accounts are configured.
- This code must not be publicly exposed on a network without authentication and additional hardening.

See [backend instructions](../backend/phase2/README.md).

See [Phase 2.5 integrated local model and SQLite instructions](PHASE-2-5-UNIFIED-INTEGRATION.md).
