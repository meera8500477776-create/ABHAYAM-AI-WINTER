# POC-07 — Local WAV-to-web integration

This milestone connects POC-05's local YAMNet adapter to the POC-06 accessibility dashboard through an explicit, same-origin WAV upload. No cloud upload, permanent file storage, microphone stream, emergency dispatch or automatic detection occurs.

## Start locally

From repository root, install Python dependencies from POC-05:

```bash
python -m pip install -r pocs/poc05_sound_recognition/requirements.txt
```

To run a **real** model, install matching TensorFlow / TensorFlow Hub packages and provide an existing local `google/yamnet/1` SavedModel with class labels. Then:

```bash
python -m pocs.poc07_local_integration.server --model-dir /path/to/yamnet-savedmodel --port 8765
```

Visit `http://127.0.0.1:8765/`, select a recording you own or have permission to use, and press **Classify selected recording**.

WAV must be signed 16-bit PCM, mono, 16,000 Hz, between 0.975 and 10 seconds. The browser sends that file to `127.0.0.1` only. The server saves it temporarily for POC-05's validator and removes it in a `finally` block after inference. The browser displays supported sound classes using POC-06's alert UI.

Simulated alert buttons still function without a model, but the local API server **will not start without a pretrained model**. Tests inject a fake predictor and never claim real-model accuracy. The model may be costly to install and downloading it is not included in this POC.

## Safety and limitations

- Model scores are not calibrated probabilities; the 0.65 alert threshold is provisional.
- The server is bound to loopback only. Do not expose its port on the internet or a LAN. No authentication is provided for local processes; do not run it in untrusted shared environments.
- Browser file selection is explicit; no background listening, live microphone, push notifications or device vibration guarantee.
- No live model inference or physical assistive-tech assessment has been verified in CI. Users must never rely solely on this system for emergency awareness.
- Cross-site browser Origins are rejected; no CORS response headers are enabled.
- Never upload private audio without informed consent. The server removes temporary uploaded files but system-level backups, crash dumps and operating-system caches are outside this prototype's control.
