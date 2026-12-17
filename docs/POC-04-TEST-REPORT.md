# POC-04 Accessible alerts — verification

Date: 2026-12-17

This proof of concept provides a deterministic event-label-to-accessible-alert transformation. It does not classify microphone audio.

## Tests

GitHub Actions executes `python -m pytest -q pocs/poc04_alerts/tests` using Python 3.11.

Test coverage: all seven supported events, rejection of malformed labels/confidences/timestamps, alert metadata, reduced duplicate low-risk alerts, non-suppressed high-severity events, stale-event filtering, output JSON, and local demo.

## Limitations

- No real sensor sound recognition, deployed frontend, or device haptic testing.
- Not certified for emergencies, and false positives/negatives remain possible in future integrations.
- Live AWS verification for POCs 01–03 is still pending.

The exact CI pass/fail result must be checked from GitHub Actions after push.
