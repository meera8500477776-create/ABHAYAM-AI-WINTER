# Phase 3.5 — Frontend final integration and handoff

## Implemented
- Enforce mode-aware access to microphone and local WAV controls in the browser: both remain disabled unless **the real local-model server** reports model mode *and* the user signs in.
- Simulation-only and SQLite-only dashboards never silently activate microphone capture or file classification, including after sign-in.
- Sign-out disables audio controls and requests stopping microphone capture.
- Real Chromium browser regression for authenticated SQLite: initial locked state, sign-in, explicit consent to store alerts, simulation, persistence, restore, acknowledgement, accessibility preferences, logout, login and delete.
- Keep the Phase 3.4 Chromium axe/keyboard/mobile test; add a separate axe scan for the signed-out SQLite dashboard.
- Preserve AWS boundary: no cloud services added; all test work happens on local, transient CI servers.

## Engineering validation
GitHub Actions runs Python integration tests, Node unit tests, two Chromium end-to-end scripts, and WCAG-tagged automated axe tests. Simulation-only and SQLite-only browser modes are exercised. Unified local-model HTTP endpoints already have fake-predictor integration tests in Phase 2.5; **real YAMNet inference is not verified**.

## Known limitations and next phase prerequisites
1. **Manual screen readers**: Windows NVDA/Chrome, Android TalkBack, iOS VoiceOver, keyboard focus at 200%/400% zoom, forced-colors and Telugu accessibility have not been evaluated with end users.
2. **Physical-device behavior**: microphone permission/revocation, vibration, actual mobile backgrounding, and hardware performance are untested.
3. **Real-world AI**: no validated pretrained YAMNet accuracy/latency, ambient noise false alarms, calibration, or bias analysis yet. Never treat the prototype as a safety alarm.
4. **Accounts/cloud**: single-user loopback auth only; no public-hosting IAM/TLS/KMS architecture or AWS production security verification. The AWS Well-Architected checklist remains a design register, not a certification.
5. **Branches**: PRs #1 through current phase are stacked, unmerged. Review them in dependency order before release.

Next project phase: **Phase 4 — sound and speech AI integration**. This requires actual model installation, representative non-sensitive test audio and optional consented AWS STT/TTS trials; do not pretend mocked tests cover these.
