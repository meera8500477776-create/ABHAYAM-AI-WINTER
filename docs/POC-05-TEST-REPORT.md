# POC-05 — test and validation report

Date: 2026-12-17

## Implemented

- Local 16 kHz/16-bit mono WAV file parser with duration/size limits, normalized NumPy waveform.
- Optional, explicit local TensorFlow Hub YAMNet SavedModel adapter (not downloaded by the project).
- AudioSet class map validation, allowlisted detection rules and score checks.
- Integration with POC-04 accessible alert JSON without microphone access or cloud requests.
- Mock model tests and generated PCM WAV fixtures; CI covers POC-04 and POC-05.

## Verification boundaries

- Actual pretrained YAMNet inference, precision/recall on real ambient sounds, microphone/phone UI and vibration behavior are **not tested** by offline CI.
- Tests with fake prediction scores check integration and safe input/output behavior, not model recognition accuracy.
- CI result should be checked after pushing this branch.
- Previous POC-01 through POC-04 live service and deployment gaps remain separate.

## Reproducible CI command

```bash
python -m pip install -r pocs/poc05_sound_recognition/requirements.txt
python -m pytest -q pocs/poc04_alerts/tests pocs/poc05_sound_recognition/tests
```
