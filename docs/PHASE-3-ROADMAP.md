# ABHAYAM AI — Phase 3: Full Frontend and Accessibility Design

Phase 3 is **under development**, not yet complete.

## Milestones
1. **3.1 Accessible dashboard foundation (this PR):** refine mobile responsiveness, enlarged keyboard/touch targets, skip navigation, reduced-motion behavior, priority summaries, history filtering, and automated regression checks.
2. **3.2 Frontend information architecture (implemented):** clearer navigation, truthful simulation/SQLite/AI mode descriptions, 3-step onboarding, and user-friendly guidance with safe fallback.
3. **3.3 Personalized visual/haptic alerts (implemented):** session-only gentle/standard/strong vibration profiles, standard/bold visual presentation, priority labels and safe preview without microphones or saved events. Real haptic device testing remains pending.
4. **3.4 Automated accessibility QA (implemented):** Chromium axe WCAG-tagged smoke scans, keyboard navigation, narrow viewport reflow and contrast/readability fixes. **Manual** NVDA/TalkBack, zoom, device haptics and assistive-tech verification are still required; see `PHASE-3-4-ACCESSIBILITY-QA.md`.
5. **3.5 Integrated frontend polish:** browser-level end-to-end tests, final design audit and real-device testing checklist.

## Phase 3.1 test boundaries
CI tests history filter logic, visible markup hooks, static asset serving and existing Python/JavaScript behavior. **Passing tests do not prove WCAG compliance** or correct behavior with actual screen readers, physical vibration or microphone hardware. A live model is not installed or verified in CI.

Use any supported local frontend entrypoint inherited from Phases 1–2. Simulation and SQLite modes remain available; model-enabled mode requires a separately installed YAMNet.

Current Phase 3.2 review also adds an [AWS Well-Architected alignment register](AWS-WELL-ARCHITECTED-ALIGNMENT.md), distinguishing local controls from still-required AWS deployment safeguards.

Phase 3.3: [Personalized alert controls and verification limits](PHASE-3-3-PERSONALIZED-ALERTS.md).
