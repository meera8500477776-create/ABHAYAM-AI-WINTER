"""Offline WAV -> YAMNet -> accessible alert pipeline.

This module never downloads a model, records audio, or calls a cloud API.
Model probabilities are uncalibrated; alerts are demonstration-only.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import wave
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable, Sequence

import numpy as np

from pocs.poc04_alerts.engine import AlertEngine

SAMPLE_RATE = 16000
MAX_SECONDS = 10
MIN_SECONDS = 0.975
TARGET_CLASSES: dict[str, str] = {
    "Fire alarm": "fire_alarm",
    "Smoke detector, smoke alarm": "smoke_alarm",
    "Siren": "emergency_siren",
    "Vehicle horn, car horn, honking": "car_horn",
    "Doorbell": "doorbell",
    "Knock": "knock",
    "Baby cry, infant cry": "baby_cry",
}


class AudioError(ValueError):
    """Invalid, oversized or unsupported local audio."""


@dataclass(frozen=True)
class Detection:
    event: str
    score: float
    source_label: str


def load_wav(path: str | Path) -> np.ndarray:
    """Read only bounded 16 kHz/mono/16-bit PCM WAV; no user audio is transmitted."""
    file = Path(path)
    if not file.is_file() or file.is_symlink():
        raise AudioError("Input must be a regular local WAV file")
    if file.stat().st_size > SAMPLE_RATE * MAX_SECONDS * 2 + 4096:
        raise AudioError("WAV file is too large")
    try:
        with wave.open(str(file), "rb") as audio:
            if audio.getcomptype() != "NONE" or audio.getnchannels() != 1 or audio.getsampwidth() != 2 or audio.getframerate() != SAMPLE_RATE:
                raise AudioError("Only uncompressed mono 16-bit PCM at 16000 Hz is supported")
            count = audio.getnframes()
            if not int(MIN_SECONDS * SAMPLE_RATE) <= count <= MAX_SECONDS * SAMPLE_RATE:
                raise AudioError("WAV length must be between 0.975 and 10 seconds")
            samples = audio.readframes(count)
            if len(samples) != count * 2:
                raise AudioError("Truncated WAV data")
    except (OSError, EOFError, wave.Error) as exc:
        raise AudioError("Invalid WAV file") from exc
    waveform = np.frombuffer(samples, dtype="<i2").astype(np.float32) / 32768.0
    if not np.all(np.isfinite(waveform)):
        raise AudioError("Invalid audio samples")
    return waveform


def read_class_map(path: str | Path) -> list[str]:
    """Read the class CSV included with the local YAMNet model."""
    file = Path(path)
    if not file.is_file() or file.is_symlink() or file.stat().st_size > 100_000:
        raise AudioError("Missing or invalid YAMNet class map")
    with file.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows or len(rows) > 1000 or not {"index", "display_name"}.issubset(rows[0]):
        raise AudioError("Malformed YAMNet class map")
    try:
        indices = [int(row["index"]) for row in rows]
    except (ValueError, TypeError, KeyError) as exc:
        raise AudioError("Malformed YAMNet class indices") from exc
    if indices != list(range(len(rows))):
        raise AudioError("YAMNet class indices must be contiguous and ordered")
    return [row["display_name"] for row in rows]


def map_scores(scores: np.ndarray, labels: Sequence[str], threshold: float = 0.65) -> list[Detection]:
    """Return only allowlisted class detections above threshold.

    YAMNet scores are not calibrated safety probabilities.
    """
    arr = np.asarray(scores, dtype=np.float32)
    if arr.ndim != 2 or arr.shape[0] < 1 or arr.shape[1] != len(labels):
        raise AudioError("Model scores and class map have incompatible shapes")
    if not np.isfinite(arr).all() or np.any(arr < 0) or np.any(arr > 1):
        raise AudioError("Model returned invalid class scores")
    if not isinstance(threshold, (int, float)) or isinstance(threshold, bool) or not math.isfinite(threshold) or not 0 < threshold <= 1:
        raise AudioError("Invalid detection threshold")
    detected: dict[str, Detection] = {}
    for i, name in enumerate(labels):
        label = TARGET_CLASSES.get(name)
        if label is None:
            continue
        score = float(np.max(arr[:, i]))
        if score >= threshold:
            existing = detected.get(label)
            if existing is None or score > existing.score:
                detected[label] = Detection(label, round(score, 5), name)
    return sorted(detected.values(), key=lambda entry: (-entry.score, entry.event))


class LocalYAMNet:
    """Load a previously downloaded TensorFlow Hub YAMNet SavedModel from disk."""

    def __init__(self, directory: str | Path):
        model_path = Path(directory)
        if not model_path.is_dir() or not (model_path / "saved_model.pb").is_file():
            raise AudioError("A local YAMNet SavedModel directory is required")
        try:
            import tensorflow_hub as hub
            self.model = hub.load(str(model_path))
        except (ImportError, OSError, ValueError) as exc:
            raise AudioError("Unable to load local YAMNet; install TensorFlow and tensorflow-hub") from exc
        raw_path = self.model.class_map_path().numpy()
        class_path = raw_path.decode("utf-8") if isinstance(raw_path, bytes) else str(raw_path)
        self.labels = read_class_map(class_path)

    def predict(self, waveform: np.ndarray) -> tuple[np.ndarray, list[str]]:
        scores, _embeddings, _spectrogram = self.model(waveform)
        return np.asarray(scores.numpy()), self.labels


def recognize(path: str | Path, predictor: Any, threshold: float = 0.65) -> list[Detection]:
    """Execute audio inference with an injectable local model."""
    waveform = load_wav(path)
    scores, labels = predictor.predict(waveform)
    return map_scores(scores, labels, threshold)


def recognize_and_alert(path: str | Path, predictor: Any, threshold: float = 0.65, engine: AlertEngine | None = None) -> list[dict]:
    """Demonstrate the connection to POC-04; does not dispatch or display alarms."""
    alerts = []
    alert_engine = engine or AlertEngine()
    for detection in recognize(path, predictor, threshold):
        alert = alert_engine.process(detection.event, detection.score)
        if alert is not None:
            alerts.append(asdict(alert))
    return alerts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ABHAYAM POC-05: offline sound-event recognition")
    parser.add_argument("--wav", required=True, help="Local, consented PCM16 mono 16k WAV")
    parser.add_argument("--model-dir", required=True, help="Existing local YAMNet SavedModel directory")
    parser.add_argument("--threshold", type=float, default=0.65)
    args = parser.parse_args(argv)
    try:
        predictor = LocalYAMNet(args.model_dir)
        alerts = recognize_and_alert(args.wav, predictor, args.threshold)
        print(json.dumps({"status": "ok", "alerts": alerts}, ensure_ascii=False))
        return 0
    except AudioError as exc:
        print(json.dumps({"status": "validation_error", "message": str(exc)}))
        return 2
    except Exception as exc:
        print(json.dumps({"status": "inference_error", "message": f"Offline inference failed ({type(exc).__name__})"}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
