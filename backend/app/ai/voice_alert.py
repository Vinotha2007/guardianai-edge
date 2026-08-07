"""
voice_alert.py — Generates spoken safety alerts.

Two modes:
  - Edge/offline: pyttsx3 (works fully offline, ideal for an Arm edge box with a local speaker —
    no internet dependency in a factory environment, which is a real deployment constraint).
  - Browser: the frontend also uses the Web Speech API (SpeechSynthesis) directly for zero-latency
    dashboard-side announcements; this module is for the edge-device-side PA/speaker output.
"""
import logging

logger = logging.getLogger("guardianai.voice")

ALERT_PHRASES = {
    "no_helmet": "Warning. Worker without helmet detected in {zone}. Please put on required PPE.",
    "no_vest": "Warning. Worker without safety vest detected in {zone}.",
    "fall": "Emergency. Worker down in {zone}. First aid team dispatched.",
    "fire": "Emergency. Fire detected in {zone}. Evacuate immediately.",
    "smoke": "Warning. Smoke detected in {zone}. Please investigate.",
    "intrusion": "Warning. Unauthorized entry detected in {zone}.",
    "machine": "Warning. Abnormal machine vibration detected in {zone}. Inspect equipment.",
}


def build_phrase(hazard_type: str, zone: str = "the monitored zone") -> str:
    template = ALERT_PHRASES.get(hazard_type, "Warning. Safety hazard detected in {zone}.")
    return template.format(zone=zone)


class VoiceAlertEngine:
    def __init__(self, enabled: bool = True):
        self.enabled = enabled
        self._engine = None
        if enabled:
            try:
                import pyttsx3
                self._engine = pyttsx3.init()
                self._engine.setProperty("rate", 165)
            except Exception:
                self._engine = None  # gracefully degrade to log-only in headless/CI environments

    def speak(self, hazard_type: str, zone: str = "the monitored zone"):
        phrase = build_phrase(hazard_type, zone)
        logger.info(f"[VOICE ALERT] {phrase}")
        if self._engine:
            self._engine.say(phrase)
            self._engine.runAndWait()
        return phrase
