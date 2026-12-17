# ABHAYAM AI — Beyond Sound
**Winter Hackathon prototype:** accessibility-first visual and optional haptic notifications for deaf and hard-of-hearing people.

## Run the hackathon demonstration

Clone this branch and run from the repository root:

```bash
python -m pocs.poc10_demo.server --port 8765
```

Open **http://127.0.0.1:8765**.

This one-command judge demo runs **fully offline without AWS credentials, TensorFlow, YAMNet or a microphone**. It displays clearly simulated alerts for seven sound-event categories, along with accessible captions, severity indicators, acknowledgement/history, and settings. **It does not recognize sounds or provide emergency warning**.

See [full 3-minute demo runbook](docs/POC-10-DEMO-RUNBOOK.md).

## Optional real local-model integration

Real WAV classification and opt-in microphone capture are in the POC-07/08 modules, but require compatible TensorFlow packages and a separately obtained local YAMNet SavedModel.

```bash
python -m pip install -r pocs/poc05_sound_recognition/requirements.txt
python -m pocs.poc07_local_integration.server --model-dir /absolute/path/to/yamnet --port 8765
```

This is **not tested on a physical audio device** in automated CI and must not be relied on for safety-critical use.

## POC index

| POC | Description |
| --- | --- |
| 01 | AWS setup and STS identity check |
| 02 | AWS Transcribe batch speech-to-text |
| 03 | Amazon Polly English text-to-speech (Telugu not supported by Polly) |
| 04 | Local caption/haptic alert rules |
| 05 | WAV validation and optional local YAMNet integration |
| 06 | Accessible browser dashboard |
| 07 | Localhost WAV-to-browser classification API |
| 08 | Explicit opt-in browser microphone capture |
| 09 | Friendly connection diagnostics and reliability checks |
| 10 | Offline, simulation-only demo launcher and integration checks |

**Status:** implementation and mock-based CI tests have passed for earlier POCs. Actual AWS services, pretrained-model accuracy, device haptics, and assistive-technology usability still need field verification. All POC pull requests are stacked and should be reviewed and merged in dependency order.
