# POC-08 microphone awareness demo

The microphone is **off by default**. To use:
1. Install the optional local YAMNet model and TensorFlow dependencies as documented in POC-07.
2. From the repository root, run `python -m pocs.poc07_local_integration.server --model-dir /path/to/yamnet --port 8765`.
3. Open `http://127.0.0.1:8765`, select **Start microphone monitoring** and grant browser audio permission.
4. To halt, select **Stop microphone**, close the tab or revoke the browser's microphone permission.

The browser captures two-second windows using AudioWorklet and converts to mono PCM16 16kHz before sending via same-origin HTTP POST to 127.0.0.1 only. The backend deletes its temporary WAV after each inference. When the model cannot keep up, audio windows are dropped rather than creating an unbounded backlog.

**Limitations:** this is not a certified emergency, fire, medical or road-safety detector. Real model performance, microphones, operating-system audio processing, physical vibration and accessibility behavior require on-device testing. A human user must explicitly start and can immediately stop capture. No background monitoring after the page is closed. No cloud audio upload by this code.

Web Audio AudioWorklet requires compatible browsers and a secure context. Localhost is treated as potentially trustworthy by modern browsers. The local inference server is not authenticated; keep it restricted to your own computer.
