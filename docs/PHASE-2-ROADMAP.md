# ABHAYAM AI — Phase 2: Backend & Database

Phase 1 POCs #1–#10 exist as stacked feature branches. **Phase 2 has begun**; it is not finished.

## Phase 2 sub-milestones

1. **2.1 Local backend and persistence (this PR):** SQLite schema for safe alert metadata + accessibility settings; explicit localhost-only JSON API; security validation; automated integration tests.
2. **2.2 API integration:** Wire POC-06/08 frontend to an authorized local alert persistence service behind a single same-origin gateway. Storage must be opt-in, with clear/delete controls.
3. **2.3 User identity and access control:** Decide supported single-device vs multiuser model; implement authenticated sessions and consent for any shared deployment.
4. **2.4 Database evolution:** schema migrations, retention/deletion policy, pagination, and concurrency testing.
5. **2.5 Integrations/observability:** typed API contracts, error handling, CI, metrics without recording personal audio or sensitive locations.

## Verified versus pending

- Phase 2.1: Python/SQLite/API automated tests are run by GitHub Actions.
- Real YAMNet, AWS STT/TTS and device haptics are **not** part of this backend milestone.
- No cloud hosting or production user accounts are configured.
- This code must not be publicly exposed on a network without authentication and additional hardening.

See [backend instructions](../backend/phase2/README.md).
