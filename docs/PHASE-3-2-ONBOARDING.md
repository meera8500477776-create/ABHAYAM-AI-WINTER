# Phase 3.2 — Onboarding, Screen Organization and Mode Clarity

## Delivered

- Getting Started guidance organized into three user journeys: simulation, optional local AI detection, and opt-in alert storage.
- Truthful mode banner set by the server-provided script, never guessed from a browser URL.
- More complete section navigation with a single active aria-current location.
- Accessible native details disclosure explaining safety limitations.
- Responsive onboarding cards with keyboard-focusable links and large touch targets.
- Unit regression checks for navigation, safe mode fallback and transparent safety wording.
- Separate AWS Well-Architected alignment checklist for future cloud steps.

## Browser modes

- POC-10 simulation server => simulation-only.
- Phase 2 SQLite dashboard server => local database mode, no actual sound recognition.
- Phase 2 unified server => model-enabled mode (requires separately installed local YAMNet).
- POC-07 standalone legacy server => mode not confirmed; app does not imply database integration.

No mode enables the microphone or saved history automatically. There are no automatic phone calls, emergency service dispatches, or guaranteed safety warnings.

## Verification limits

CI tests DOM-independent navigation logic, static markup and same-origin module serving, plus previous Python/JS regressions. This is **not** a completed manual screen-reader or WCAG audit. Phase 3.3 and later milestones will extend alert personalization, user research and browser/device verification.
