# ABHAYAM AI — Phase 2: Backend & Database

Phase 1 POCs #1–#10 exist as stacked feature branches. **Phase 2 has begun**; it is not finished.

## Phase 2 sub-milestones

1. **2.1 Local backend and persistence (this PR):** SQLite schema for safe alert metadata + accessibility settings; explicit localhost-only JSON API; security validation; automated integration tests.
2. **2.2 Dashboard opt-in SQLite integration (implemented):** Serve the accessible simulator and local SQLite alert/settings API on the same localhost origin. Separate opt-ins, explicit restore and delete controls. The YAMNet model remains a separate server and is not yet unified with SQLite.
3. **2.3 Local single-user authentication (implemented):** Password from environment; PBKDF2 verification, expiring opaque sessions, login/logout, rate limits and protected saved-data API. Not a multiuser cloud account system.
4. **2.4 Database evolution (implemented):** versioned SQLite migrations for legacy schema, configurable 1–365-day retention with 200-row cap, offline backup/restore without overwrite, and concurrent-write tests. API pagination remains limited to recent records.
5. **2.5 Integrations/observability:** typed API contracts, error handling, CI, metrics without recording personal audio or sensitive locations.

## Verified versus pending

- Phase 2.1 and 2.2: Python/SQLite/API and browser-client logic tests are run by GitHub Actions.
- Real YAMNet, AWS STT/TTS and device haptics are **not** part of this backend milestone.
- No cloud hosting or production user accounts are configured.
- This code must not be publicly exposed on a network without authentication and additional hardening.

See [backend instructions](../backend/phase2/README.md).
