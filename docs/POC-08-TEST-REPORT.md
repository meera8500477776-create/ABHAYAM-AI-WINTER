# POC-08 — opt-in microphone capture (2026-12-17)

## What is implemented
- Start/Stop button, native browser microphone permission, same-origin AudioWorklet capture.
- 2-second PCM windows, 16kHz mono WAV encode and sending to localhost POC-07.
- Model detections to existing POC-06 alert history/captions, optional vibration.
- Stop cancels in-flight HTTP and closes tracks/AudioContext.
- Offline unit tests for WAV encoding, resampling, start/stop races, no late notification and mock classification.

## Not verified
No live microphone device, physical vibration, pretrained YAMNet accuracy, screen reader UX or production emergency reliability has been tested. No unattended dispatch is present. CI uses fake audio worklet and classifier response fixtures. Browser behavior still needs human/manual E2E on real devices.

See matching GitHub Actions run for actual test pass/fail.
