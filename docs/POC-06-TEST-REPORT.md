# POC-06 — Accessible web dashboard verification

Date: 2026-12-17

## Scope

Static HTML/CSS/JavaScript demo offering accessible simulated event alerts, acknowledgement, session history, haptic request settings and large-text/high-contrast controls.

## Automated verification

GitHub Actions workflow: `.github/workflows/poc06-ci.yml`.
Runs syntax checks, Node built-in unit tests for the alert simulator, and static HTML checks for known accessibility hooks plus offline-only assets.

Expected limitations: these tests do **not** replace browser end-to-end testing with Playwright, screen-reader audits, mobile-device haptic testing, real YAMNet inference or human accessibility testing.

## Safety

No microphone, live alert detection, emergency dispatch, login, cloud calls, persistent data or audio upload. The fixed 92% score is explicitly labelled as simulated.

Read the GitHub Actions run for actual pass/fail and number of tests after pushing this branch.
