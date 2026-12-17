import io
import json
import wave
from pathlib import Path

import numpy as np
import pytest

from pocs.poc05_sound_recognition.detector import (
    AudioError, LocalYAMNet, TARGET_CLASSES, load_wav, map_scores,
    read_class_map, recognize, recognize_and_alert, main,
)


def make_wav(path: Path, *, rate=16000, channels=1, width=2, seconds=1.0):
    count = round(rate * seconds)
    with wave.open(str(path), "wb") as f:
        f.setnchannels(channels)
        f.setsampwidth(width)
        f.setframerate(rate)
        f.writeframes(b"\x00" * count * channels * width)
    return path


def test_reads_real_wav_bytes(tmp_path):
    data = load_wav(make_wav(tmp_path / "audio.wav"))
    assert data.dtype == np.float32
    assert data.shape == (16000,)
    assert np.all(data == 0)


@pytest.mark.parametrize("kwargs", [
    {"rate": 8000}, {"channels": 2}, {"width": 1},
    {"seconds": 0.5}, {"seconds": 10.5},
])
def test_bad_audio_formats_are_rejected(tmp_path, kwargs):
    with pytest.raises(AudioError):
        load_wav(make_wav(tmp_path / "bad.wav", **kwargs))


def test_unreadable_wav_rejected(tmp_path):
    bad = tmp_path / "bad.wav"
    bad.write_bytes(b"NOT WAV")
    with pytest.raises(AudioError):
        load_wav(bad)


def test_missing_file_rejected(tmp_path):
    with pytest.raises(AudioError):
        load_wav(tmp_path / "not-here.wav")


def test_symlink_rejected(tmp_path):
    good = make_wav(tmp_path / "good.wav")
    alias = tmp_path / "alias.wav"
    alias.symlink_to(good)
    with pytest.raises(AudioError):
        load_wav(alias)


def test_class_map_csv_read(tmp_path):
    f = tmp_path / "classes.csv"
    f.write_text('index,mid,display_name\n0,/a,Fire alarm\n1,/b,Doorbell\n')
    assert read_class_map(f) == ["Fire alarm", "Doorbell"]


@pytest.mark.parametrize("rows", [
    "not,a,map\n0,x\n",
    "index,display_name\n1,Fire alarm\n",
    "index,display_name\n0,Doorbell\n0,Fire alarm\n",
    "index,display_name\nhello,Fire alarm\n",
])
def test_bad_class_maps_rejected(tmp_path, rows):
    f = tmp_path / "bad.csv"
    f.write_text(rows)
    with pytest.raises(AudioError):
        read_class_map(f)


def test_all_supported_event_labels_map():
    labels = list(TARGET_CLASSES)
    scores = np.full((2, len(labels)), 0.9, dtype=np.float32)
    events = {x.event for x in map_scores(scores, labels)}
    assert events == set(TARGET_CLASSES.values())


def test_ignores_other_sounds_and_low_scores():
    scores = np.array([[0.99, 0.3, 0.72]], dtype=np.float32)
    detected = map_scores(scores, ["Music", "Doorbell", "Fire alarm"])
    assert len(detected) == 1 and detected[0].event == "fire_alarm"


def test_score_uses_max_across_patches():
    scores = np.array([[0.2], [0.85], [0.5]], dtype=np.float32)
    result = map_scores(scores, ["Doorbell"])
    assert result[0].score == pytest.approx(0.85)


@pytest.mark.parametrize("scores,labels", [
    (np.array([0.9]), ["Doorbell"]),
    (np.array([[0.9, 0.1]]), ["Doorbell"]),
    (np.array([[float("nan")]]), ["Doorbell"]),
    (np.array([[1.1]]), ["Doorbell"]),
    (np.array([[-0.1]]), ["Doorbell"]),
    (np.empty((0, 1)), ["Doorbell"]),
])
def test_invalid_predictions_rejected(scores, labels):
    with pytest.raises(AudioError):
        map_scores(scores, labels)


@pytest.mark.parametrize("threshold", [-1, 0, 1.1, float("nan"), True])
def test_invalid_threshold_rejected(threshold):
    with pytest.raises(AudioError):
        map_scores(np.array([[0.8]]), ["Doorbell"], threshold)


class FakePredictor:
    def __init__(self, scores, labels):
        self.scores, self.labels = scores, labels
        self.seen = None

    def predict(self, waveform):
        self.seen = waveform
        return self.scores, self.labels


def test_end_to_end_wav_to_accessible_alert(tmp_path):
    audio = make_wav(tmp_path / "consented.wav")
    fake = FakePredictor(np.array([[0.97, 0.12]]), ["Doorbell", "Music"])
    alerts = recognize_and_alert(audio, fake)
    assert len(alerts) == 1
    assert alerts[0]["event"] == "doorbell"
    assert alerts[0]["role"] == "alert"
    assert alerts[0]["confidence_percent"] == 97
    assert fake.seen.shape == (16000,)


def test_no_alert_if_target_not_present(tmp_path):
    audio = make_wav(tmp_path / "recording.wav")
    fake = FakePredictor(np.array([[0.99, 0.2]]), ["Music", "Knock"])
    assert recognize_and_alert(audio, fake) == []


def test_invalid_model_path_rejected(tmp_path):
    with pytest.raises(AudioError):
        LocalYAMNet(tmp_path)


def test_cli_invalid_local_model_json_error(tmp_path, capsys):
    audio = make_wav(tmp_path / "recording.wav")
    code = main(["--wav", str(audio), "--model-dir", str(tmp_path / "missing")])
    assert code == 2
    assert json.loads(capsys.readouterr().out)["status"] == "validation_error"
