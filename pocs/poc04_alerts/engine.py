"""Accessible local alert formatting for trusted sound-event labels.

This POC does not listen to microphones or infer events from audio.
It accepts event labels from a separate detector and must not replace
human judgment or certified safety equipment.
"""
from __future__ import annotations

import json
import math
import time
from dataclasses import asdict, dataclass
from typing import Callable

@dataclass(frozen=True)
class AlertRule:
    title: str
    caption: str
    severity: str
    color: str
    icon: str
    vibration_ms: tuple[int, ...]

RULES: dict[str, AlertRule] = {
    "fire_alarm": AlertRule("Fire alarm detected", "Possible fire alarm. Check your surroundings and follow local safety procedures.", "critical", "#B91C1C", "🚨", (500, 200, 500, 200, 500)),
    "smoke_alarm": AlertRule("Smoke alarm detected", "Possible smoke alarm. Check your surroundings and follow local safety procedures.", "critical", "#B91C1C", "🚨", (500, 200, 500, 200, 500)),
    "emergency_siren": AlertRule("Emergency siren detected", "Possible emergency vehicle or warning siren nearby. Stay alert.", "high", "#B45309", "⚠️", (350, 150, 350)),
    "car_horn": AlertRule("Vehicle horn detected", "A vehicle horn may be sounding nearby. Look around before moving.", "high", "#B45309", "🚗", (300, 150, 300)),
    "doorbell": AlertRule("Doorbell detected", "Someone may be at the door.", "low", "#1D4ED8", "🚪", (200,)),
    "knock": AlertRule("Knocking detected", "Someone may be knocking.", "low", "#1D4ED8", "🚪", (200,)),
    "baby_cry": AlertRule("Baby crying detected", "A baby may need attention.", "medium", "#7C3AED", "👶", (250, 100, 250)),
}
MIN_CONFIDENCE = 0.65
MAX_EVENT_AGE_SECONDS = 30.0
COOLDOWN_SECONDS = 8.0

@dataclass(frozen=True)
class Alert:
    event: str
    title: str
    caption: str
    severity: str
    color: str
    icon: str
    vibration_ms: tuple[int, ...]
    confidence_percent: int
    role: str = "alert"
    live_region: str = "assertive"
    requires_acknowledgment: bool = False
    safety_notice: str = "AI event recognition may be incorrect. Do not rely on it as your sole safety warning."

class InvalidEvent(ValueError):
    pass

class AlertEngine:
    """No cloud/network dependencies. The clock is injectable for deterministic tests."""

    def __init__(self, clock: Callable[[], float] | None = None):
        self._clock = clock or time.monotonic
        self._seen: dict[str, float] = {}

    def process(self, label: str, confidence: float, observed_at: float | None = None) -> Alert | None:
        if not isinstance(label, str) or label not in RULES:
            raise InvalidEvent("Unknown event label; refusing to generate a safety alert")
        if isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not math.isfinite(confidence) or not 0 <= confidence <= 1:
            raise InvalidEvent("Confidence must be a finite number between 0 and 1")
        if confidence < MIN_CONFIDENCE:
            return None
        now = self._clock()
        if not math.isfinite(now):
            raise InvalidEvent("Invalid clock value")
        if observed_at is not None:
            if isinstance(observed_at, bool) or not isinstance(observed_at, (int, float)) or not math.isfinite(observed_at):
                raise InvalidEvent("Invalid observation timestamp")
            if observed_at > now + 1 or observed_at < now - MAX_EVENT_AGE_SECONDS:
                return None
        rule = RULES[label]
        # Never suppress critical and high-risk warnings with cooldown.
        if rule.severity in ("low", "medium"):
            last = self._seen.get(label)
            if last is not None and 0 <= now - last < COOLDOWN_SECONDS:
                return None
            self._seen[label] = now
        return Alert(
            event=label, title=rule.title, caption=rule.caption,
            severity=rule.severity, color=rule.color, icon=rule.icon,
            vibration_ms=rule.vibration_ms,
            confidence_percent=round(confidence * 100),
            requires_acknowledgment=rule.severity in ("critical", "high"),
        )

def demo() -> None:
    engine = AlertEngine()
    for label, confidence in [("doorbell", 0.96), ("car_horn", 0.82), ("fire_alarm", 0.91)]:
        alert = engine.process(label, confidence)
        if alert is not None:
            print(json.dumps(asdict(alert), ensure_ascii=False))

if __name__ == "__main__":
    demo()
