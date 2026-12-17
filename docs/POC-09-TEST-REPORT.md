# POC-09 — Reliability, connection handling, and accessibility QA

This milestone removes raw connection-error language from the application, adds a local health check and makes connection status understandable to users.

## Automated checks

- JavaScript: connection success/failure, invalid responses, cancellation and timeout wording, network exception redaction, existing simulator, WAV client and microphone session tests.
- Python: localhost health and hostile Host header rejection, WAV classification API, model adapter and accessible-alert regression tests.
- CI invokes Node 22 and Python 3.11.

## Manual end-to-end acceptance checklist (not yet executed)

- [ ] Chrome and Firefox: start and stop microphone with permission allowed and denied.
- [ ] Pull network connection / shut down local server; confirm connection message is understandable and simulation still works.
- [ ] Test quiet and loud real-world recordings with local YAMNet; record false positives, false negatives, latency and device CPU.
- [ ] Screen-reader audit (NVDA and TalkBack): announcements, keyboard navigation, focus and contrast.
- [ ] Physical Android haptic tests; iOS/browser support varies.
- [ ] Verify microphone tracks stop after clicking Stop and closing the tab.
- [ ] Obtain consent from anyone recorded; delete retained samples; evaluate actual safety use limitations.

**CI with fake models cannot establish real model accuracy, device/browser behavior or certified emergency readiness.**

Use the GitHub Actions result for actual pass/fail numbers.
