import json
import math
from dataclasses import asdict

import pytest

from pocs.poc04_alerts.engine import (
    AlertEngine, InvalidEvent, RULES, MIN_CONFIDENCE, demo,
)


@pytest.mark.parametrize("label", sorted(RULES))
def test_every_known_event_generates_accessible_alert(label):
    result = AlertEngine(clock=lambda: 100).process(label, 0.93)
    assert result is not None
    assert result.title
    assert result.caption
    assert result.icon
    assert result.color.startswith("#")
    assert result.role == "alert"
    assert result.live_region == "assertive"
    assert len(result.vibration_ms) >= 1
    assert result.confidence_percent == 93
    assert "may be incorrect" in result.safety_notice


@pytest.mark.parametrize("label", ["unknown", "Fire Alarm", "", "fire_alarm ", None, "<script>"])
def test_unknown_event_is_rejected(label):
    with pytest.raises(InvalidEvent):
        AlertEngine().process(label, 0.99)


@pytest.mark.parametrize("confidence", [-1, 2, math.nan, math.inf, -math.inf, None, True, "0.9"])
def test_bad_confidence_rejected(confidence):
    with pytest.raises(InvalidEvent):
        AlertEngine().process("doorbell", confidence)


def test_below_threshold_does_not_warn():
    assert AlertEngine().process("fire_alarm", MIN_CONFIDENCE - 0.01) is None


def test_confidence_at_threshold_passes():
    assert AlertEngine().process("doorbell", MIN_CONFIDENCE) is not None


def test_low_risk_cooldown_then_reset():
    t = [10.0]
    engine = AlertEngine(clock=lambda: t[0])
    assert engine.process("doorbell", 0.9) is not None
    t[0] = 14.0
    assert engine.process("doorbell", 0.9) is None
    t[0] = 18.1
    assert engine.process("doorbell", 0.9) is not None


def test_cooldown_is_per_event():
    engine = AlertEngine(clock=lambda: 10)
    assert engine.process("doorbell", 0.9) is not None
    assert engine.process("knock", 0.9) is not None


@pytest.mark.parametrize("label", ["fire_alarm", "smoke_alarm", "car_horn", "emergency_siren"])
def test_important_warnings_are_not_rate_suppressed(label):
    engine = AlertEngine(clock=lambda: 10)
    first = engine.process(label, 0.9)
    second = engine.process(label, 0.9)
    assert first is not None and second is not None
    assert first.requires_acknowledgment


def test_low_risk_does_not_need_acknowledgment():
    assert not AlertEngine().process("doorbell", 0.9).requires_acknowledgment


def test_observation_too_old_or_future_ignored():
    engine = AlertEngine(clock=lambda: 100)
    assert engine.process("fire_alarm", 0.9, observed_at=60) is None
    assert engine.process("fire_alarm", 0.9, observed_at=102) is None
    assert engine.process("fire_alarm", 0.9, observed_at=99) is not None


@pytest.mark.parametrize("observed_at", [None, 99, math.inf, math.nan, True, "yesterday"])
def test_observed_at_validation(observed_at):
    engine = AlertEngine(clock=lambda: 100)
    if observed_at is None or observed_at == 99:
        assert engine.process("doorbell", 0.9, observed_at) is not None
    else:
        with pytest.raises(InvalidEvent):
            engine.process("doorbell", 0.9, observed_at)


def test_invalid_clock_rejected():
    with pytest.raises(InvalidEvent):
        AlertEngine(clock=lambda: math.nan).process("car_horn", 0.95)


def test_demo_emits_json_without_cloud_calls(capsys):
    demo()
    rows = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert [row["event"] for row in rows] == ["doorbell", "car_horn", "fire_alarm"]
    assert rows[-1]["severity"] == "critical"


def test_alert_is_serializable_and_no_raw_audio_data():
    result = AlertEngine(clock=lambda: 20).process("baby_cry", 0.87)
    payload = json.dumps(asdict(result))
    assert "baby_cry" in payload
    assert "audio_bytes" not in payload


def test_low_confidence_does_not_enter_cooldown():
    engine = AlertEngine(clock=lambda: 10)
    assert engine.process("doorbell", 0.2) is None
    assert engine.process("doorbell", 0.9) is not None
