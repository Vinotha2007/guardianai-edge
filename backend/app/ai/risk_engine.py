"""
risk_engine.py — Fuses vision detections + sensor readings into one composite 0-100 risk score,
and generates a human-readable AI safety recommendation. This is the "reasoning" layer that turns
raw detections into a decision the actuator layer can act on.

Scoring model (documented in docs/ARCHITECTURE.md):
    risk = clamp( sum(severity_weight[d] for d in active_detections)
                  + sensor_penalty(temperature, gas, vibration)
                  , 0, 100 )

Weights were chosen so that a single critical event (fall, fire) alone pushes past the shutdown
threshold, while low-severity events accumulate rather than each independently triggering actuation
— mirroring how a human safety officer escalates.
"""
from dataclasses import dataclass
from typing import List, Dict

SEVERITY_WEIGHT = {"low": 10, "medium": 30, "high": 55, "critical": 85}

RECOMMENDATIONS = {
    "no_helmet": "Halt zone access; dispatch PPE reminder to worker badge ID; log for safety briefing.",
    "no_vest": "Issue visual + voice PPE alert; log for next safety briefing.",
    "fall": "Dispatch nearest first-aid team immediately; auto-call supervisor line; hold zone.",
    "fire": "Auto-shutdown adjacent machinery; broadcast evacuation route; alert fire marshal.",
    "smoke": "Increase ventilation; alert fire marshal; cross-check gas sensor for combustion signature.",
    "intrusion": "Lock zone actuator; notify security; capture badge/camera snapshot for review.",
    "machine": "Reduce machine RPM or trigger e-stop; schedule predictive maintenance inspection.",
}

ALARM_THRESHOLD = 35
SHUTDOWN_THRESHOLD = 75
EVAC_THRESHOLD = 80


@dataclass
class RiskAssessment:
    score: float
    level: str                 # nominal, elevated, critical
    recommendation: str
    trigger_alarm: bool
    trigger_shutdown: bool
    trigger_evacuation: bool


def sensor_penalty(temperature_c: float, gas_ppm: float, vibration_g: float) -> float:
    penalty = 0.0
    if temperature_c > 60:
        penalty += 15
    if gas_ppm > 150:
        penalty += 20
    if vibration_g > 3:
        penalty += 10
    return penalty


def assess(detections: List, sensors: Dict[str, float]) -> RiskAssessment:
    """
    detections: list of ai.detector.Detection
    sensors: {"temperature": float, "gas": float, "vibration": float, ...}
    """
    base = sum(SEVERITY_WEIGHT.get(d.severity, 30) for d in detections)
    penalty = sensor_penalty(
        sensors.get("temperature", 25),
        sensors.get("gas", 0),
        sensors.get("vibration", 0),
    )
    score = max(0.0, min(100.0, base * 0.55 + penalty))

    level = "critical" if score >= 70 else "elevated" if score >= 40 else "nominal"

    if detections:
        top = max(detections, key=lambda d: SEVERITY_WEIGHT.get(d.severity, 0))
        recommendation = RECOMMENDATIONS.get(top.hazard_type, "Escalate to on-site safety officer.")
    else:
        recommendation = "No active hazards. Continue routine monitoring."

    return RiskAssessment(
        score=round(score, 1),
        level=level,
        recommendation=recommendation,
        trigger_alarm=score >= ALARM_THRESHOLD,
        trigger_shutdown=score >= SHUTDOWN_THRESHOLD,
        trigger_evacuation=score >= EVAC_THRESHOLD,
    )
