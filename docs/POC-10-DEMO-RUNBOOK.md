# ABHAYAM AI — Hackathon Demo Runbook (POC-10)

## One-command simulation demo (recommended for judges)

From the project root with Python 3.11 or later:

```bash
python -m pocs.poc10_demo.server --port 8765
```

Open **http://127.0.0.1:8765**.

This mode works **without AWS credentials, YAMNet, TensorFlow, the internet, a microphone, or a paid service**. The demo server only serves static assets plus a mode/health response. It never classifies audio. Microphone and file-based classification controls are visually disabled and labeled clearly. Simulator buttons, alerts, history, acknowledgements, high-contrast, larger text, and optional vibration requests can still be demonstrated (vibration hardware behavior is not guaranteed).

Stop with Ctrl+C.

## Suggested 3-minute presentation

1. **0:00–0:30 | Problem:** deaf and hard-of-hearing people may miss environmental cues when moving through busy winter/festival settings. We prototype alternate visual/haptic communication of events, not a certified emergency warning product.
2. **0:30–1:00 | Show privacy:** simulation mode requires no microphone or uploaded audio. Explain opt-in live listening and local-only inference in the separate prototype.
3. **1:00–1:45 | Simulate:** choose Doorbell, Car Horn, and Fire Alarm. Point out severity and caption differences. Acknowledge an event.
4. **1:45–2:15 | Accessibility:** enable high contrast, larger text, optionally vibration on supported devices. Navigate with Tab and Enter.
5. **2:15–2:45 | Architecture:** POC-05 validates local 16kHz WAV audio, optional YAMNet scores feed POC-04, POC-07 links to the website, and POC-08 adds explicit opt-in microphone windows.
6. **2:45–3:00 | Validation and limitations:** show GitHub CI; explain no certified safety detection and real-model field testing is outstanding.

## Optional real-model demo — separate command and prerequisites

Install compatible TensorFlow and TensorFlow Hub libraries and an authentic local YAMNet SavedModel. Then from project root:

```bash
python -m pocs.poc07_local_integration.server --model-dir /absolute/path/to/yamnet --port 8765
```

The local-model server supports explicitly selected WAV clips and opt-in microphone processing. Do not use this as a real-world emergency alarm. Never run both servers on the same port at once. If you cannot run a model, choose the simulation demo; never fabricate AI recognition results.

## Manual acceptance (not certified by CI)

- [ ] Test using Chrome/Firefox and keyboard navigation, NVDA and TalkBack.
- [ ] Confirm audio permission is denied by the simulation server.
- [ ] Test opt-in microphone Start/Stop on an actual device with the real-model server.
- [ ] Evaluate false positives, false negatives and latency on consented real-world clips.
- [ ] Verify vibration hardware on supported Android devices and provide redundant visual alerts.
- [ ] Retest when offline; simulator should remain functional on the loopback server.
- [ ] Confirm responsible audio consent and recording retention/deletion procedures.

## Merge plan

PRs #1–#10 are stacked feature branches. Review and merge in dependency order or consolidate them into a final integration PR. Do not equate CI passing with real-device or emergency-safety validation.
