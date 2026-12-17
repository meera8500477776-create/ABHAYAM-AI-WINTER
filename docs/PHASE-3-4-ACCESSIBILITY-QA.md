# ABHAYAM AI — Phase 3.4 Accessibility QA

**Status:** automated browser-based accessibility smoke checks implemented; manual assistive-technology validation remains **NOT EXECUTED**. Passing an axe scan does not establish WCAG conformance.

## Automated tests
The new GitHub workflow launches Chromium against the simulation-only localhost dashboard and runs @axe-core/playwright with WCAG 2.0/2.1/2.2 A/AA tags. It also checks skip-link focus, active section indicator, a simulated doorbell alert, history filtering, visual sample preview, and a 320px viewport without page-level horizontal overflow. Regression suites exercise API, auth, retention and existing user-facing JS.

The smoke test **does not** enable microphone or AWS/cloud access, write user audio, or assume any AI model exists. Browser audit results are limited to what automated rules can inspect; the test covers a small set of user flows, not every possible application state.

## Fixes in this milestone
- Distinct accessible names for vibration, high contrast, large text, alert history saving, and preferences saving.
- Clearer muted text colors and larger small status descriptions for readability.
- Visible keyboard focus rings on links, buttons, selects, form inputs and the details disclosure.
- Narrow-screen reflow at 320px, flex-wrapped controls, and forced-colors borders.
- Preserve explanatory priority text and simulated-versus-real model distinctions; no color-only alerts.
- **Confirmed finding:** Chromium axe reported footer text contrast of 2.79:1 against the page background; updated footer foreground to a darker color and reran the accessibility scan.

## Manual testing matrix — NOT YET EXECUTED
Test with consented participants where possible. Log actual browser/device/OS version, steps, expected vs observed, screenshot (without private data), defect severity, tester and date.

| ID | Browser/device | Action | Pass condition | Status |
| --- | --- | --- | --- | --- |
| K01 | Windows Chrome + keyboard | Tab from page start through navigation, all buttons, settings and login | Correct focus order; no trap; focus indicator visible | Not tested |
| K02 | Windows Chrome + keyboard | Shift+Tab, Enter/Space to activate buttons and details | Equivalent features without mouse | Not tested |
| SR01 | NVDA + Chrome/Firefox | Navigate landmarks/headings and sample alerts | Clear labels, correct priorities and status announcements | Not tested |
| SR02 | TalkBack + Android Chrome | Test event buttons, history filter, acknowledge and microphone controls | Understandable semantics and status | Not tested |
| V01 | Chrome/Firefox desktop | 200% and 400% zoom | No lost information/overlapping interactive content | Not tested |
| V02 | Android/iOS phone | 320px / 360px portrait, landscape, 200% text | Readable, no clipping, controls reachable | Not tested |
| C01 | Windows High Contrast / forced colors | Navigate alerts and buttons | Severity conveyed by text; visible focus/borders | Not tested |
| M01 | Reduce Motion OS setting | Preview alerts and navigation | No forced animations or harmful motion | Not tested |
| H01 | Android Chrome with vibration hardware | Enable vibration and test gentle/standard/strong | Optional feedback works or informative fallback | Not tested |
| P01 | Chrome/Firefox | Deny microphone, click stop, close page | No unexpected capture; resources released | Not tested |
| P02 | Local SQLite + authorized login | Opt-in save, restore, delete, logout | Explicit consent respected; no audio saved | Not tested |

## Evaluation references
- W3C WCAG 2.2: https://www.w3.org/TR/WCAG22/
- W3C WAI Evaluation Overview: https://www.w3.org/WAI/test-evaluate/
- W3C WAI accessibility evaluation tools: https://www.w3.org/WAI/test-evaluate/tools/

### Remaining gaps
Full WCAG-EM conformance evaluation, manual screen reader verification, real devices, service-worker or installability accessibility, localized Telugu screen-reader behavior, real YAMNet audio validity and vibration hardware remain outside these automated scans. None are certified.

AWS Well-Architected constraints are unchanged: no new AWS services, permissions or billing in this local accessibility work. See `docs/AWS-WELL-ARCHITECTED-ALIGNMENT.md`.
