# POC-04 — Accessible local alert engine

Converts **trusted, already-classified event labels** into visual captions, prominent icon/color, ARIA `role=alert` metadata and vibration patterns for a future phone/website frontend. All conversion runs locally, with **zero cloud/API calls**.

Supported demonstration events:
`fire_alarm`, `smoke_alarm`, `emergency_siren`, `car_horn`, `doorbell`, `knock`, `baby_cry`.

## Local demo

From the repository root:

```bash
python -m pocs.poc04_alerts.engine
python -m pip install pytest
python -m pytest -q pocs/poc04_alerts/tests
```

The demo emits JSON alert payloads. A frontend should render readable text and icons, not use color or vibration alone. For browsers, vibration requires compatible hardware and browser permission/policy; these patterns are **instructions, not proof** that a device vibrated.

## Safety boundaries

- **Not an audio recognizer**: no microphone, live sound detection, model, audio upload or sensor integration is present yet. Event labels are simulated/injected.
- **Not an emergency dispatch system**: do not automatically call responders or treat this as a certified alarm.
- Threshold: `confidence >= 0.65`; low-confidence input is discarded. This is a POC threshold, not a validated accuracy calibration.
- Low/medium-priority events have an eight-second per-label cooldown; critical/high warnings are never suppressed by it.
- Labels are allowlisted; stale readings older than 30 seconds are ignored when an observation time is supplied.
- Actual haptic vibration, display/browser rendering, sensor accuracy, user opt-in and usability testing remain future integration tasks.
