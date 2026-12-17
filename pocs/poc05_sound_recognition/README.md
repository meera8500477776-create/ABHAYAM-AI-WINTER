# POC-05: Offline sound-event recognition with YAMNet

**Objective:** a real local audio inference pathway, connecting a previously downloaded YAMNet SavedModel to the accessible alert engine from POC-04.

This code reads a **local, consented WAV file**, passes a normalized waveform to a locally loaded model, maps YAMNet AudioSet class labels to ABHAYAM labels and formats alert metadata. It never records the microphone, uploads audio, calls AWS, downloads a model at runtime, or dispatches emergency services.

## Local automated tests (no ML download)

From repository root:

```bash
python -m pip install -r pocs/poc05_sound_recognition/requirements.txt
python -m pytest -q pocs/poc04_alerts/tests pocs/poc05_sound_recognition/tests
```

Tests use real generated WAV bytes and an injected fake model, **not** a pretrained YAMNet inference run.

## Optional real local inference

YAMNet requires a locally stored TensorFlow Hub `google/yamnet/1` SavedModel, including its class-map asset. Prepare this **separately**, review its licensing and security, and install matching `tensorflow` and `tensorflow-hub` packages in your own environment. The model should be downloaded only by an explicit user action, never by the POC or CI.

Example command after installing optional dependencies and providing both artifacts:

```bash
python -m pocs.poc05_sound_recognition.detector \
  --wav /path/to/consented-16000Hz-mono-pcm16.wav \
  --model-dir /path/to/local-yamnet-savedmodel \
  --threshold 0.65
```

Only uncompressed **16 kHz, mono, signed 16-bit PCM WAV** files between **0.975 and 10 seconds** are supported. No automatic resampling, file-system crawling, network listening or persistent recording is included.

Supported YAMNet class mapping includes `Fire alarm`, `Smoke detector, smoke alarm`, `Siren`, `Vehicle horn, car horn, honking`, `Doorbell`, `Knock` and `Baby cry, infant cry`. Model outputs are framewise class **scores**, not verified or calibrated probabilities.

## Safety limitations

- **Not a certified emergency detector**. A high model score does not guarantee that a real fire or vehicle siren exists. False negatives are also possible. Do not use this software as the sole warning for emergencies.
- The 0.65 threshold is a prototype decision rule; it has **not** been calibrated on real-world sounds. POC-04 renders captions, colors/icons and proposed vibration metadata; there is no phone vibration, microphone monitoring or production frontend in this POC.
- Not suitable for unattended real-world safety use until field testing, representative datasets, user opt-in, model fairness/accuracy checks, and accessibility/usability testing have been completed.
- Recorded audio is sensitive. Obtain consent, retain only as necessary and delete according to your policy. Model files and real audio clips are not committed to GitHub.

## References

- https://www.tensorflow.org/hub/tutorials/yamnet
- https://github.com/tensorflow/models/blob/master/research/audioset/yamnet/yamnet_class_map.csv
