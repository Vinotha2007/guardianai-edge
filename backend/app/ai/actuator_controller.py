"""
actuator_controller.py — The Physical AI action layer.

This is what separates GuardianAI Edge from a vision-only demo: risk assessments here are converted
into *real-world side effects*. On the hackathon rig these are simulated (logged + broadcast over
WebSocket to the dashboard's actuator panel); the same interface (`trigger`/`reset`) is designed to
map 1:1 onto real hardware:

    - alarm               -> GPIO relay driving a siren/strobe, or a smart-plug HTTP call
    - machine_shutdown     -> relay cutting contactor coil power / PLC digital-output write
    - evacuation_broadcast -> PA system trigger (SIP call / GPIO) + push notification fan-out

Swapping simulation for hardware is a matter of implementing `_drive_gpio()` / `_call_plc()` — the
risk engine and dashboard code do not change.
"""
import os
import time
import json
import logging
from dataclasses import dataclass, asdict
from typing import Callable, Dict, Optional

logger = logging.getLogger("guardianai.actuators")

SUPERVISOR_WEBHOOK_URL = os.getenv("SUPERVISOR_WEBHOOK_URL", "")


@dataclass
class ActuatorState:
    alarm: bool = False
    machine_shutdown: bool = False
    evacuation_broadcast: bool = False
    last_triggered_by_risk_score: Optional[float] = None
    last_updated: float = 0.0


class ActuatorController:
    def __init__(self, broadcast_fn: Optional[Callable[[dict], None]] = None):
        """
        broadcast_fn: callback used to push actuator-state changes to connected WebSocket clients
                      (wired up in websocket_manager.py). Kept decoupled so this module has no
                      FastAPI/async dependency and is trivially unit-testable.
        """
        self.state = ActuatorState()
        self._broadcast = broadcast_fn or (lambda payload: None)

    def apply(self, risk_assessment) -> ActuatorState:
        changed = False
        if risk_assessment.trigger_alarm != self.state.alarm:
            self._set("alarm", risk_assessment.trigger_alarm, risk_assessment.score)
            changed = True
        if risk_assessment.trigger_shutdown != self.state.machine_shutdown:
            self._set("machine_shutdown", risk_assessment.trigger_shutdown, risk_assessment.score)
            changed = True
        if risk_assessment.trigger_evacuation != self.state.evacuation_broadcast:
            self._set("evacuation_broadcast", risk_assessment.trigger_evacuation, risk_assessment.score)
            changed = True
        if changed:
            self.state.last_updated = time.time()
            self._broadcast({"type": "actuator_update", "state": asdict(self.state)})
        return self.state

    def _set(self, name: str, value: bool, risk_score: float):
        setattr(self.state, name, value)
        self.state.last_triggered_by_risk_score = risk_score
        action = "TRIGGERED" if value else "RESET"
        logger.warning(f"[ACTUATOR] {name} -> {action} (risk={risk_score})")
        self._drive_physical_output(name, value)
        if value:
            self._notify_supervisor(name, risk_score)

    # ---- physical/simulated I/O boundary -----------------------------------------------------
    def _drive_physical_output(self, actuator: str, value: bool):
        """
        Simulation: writes to a local 'virtual GPIO' log file so the state is inspectable and
        demoable without hardware. On real Arm edge hardware (RPi/Jetson), replace this with e.g.:
            import RPi.GPIO as GPIO; GPIO.output(PIN_MAP[actuator], GPIO.HIGH if value else GPIO.LOW)
        """
        with open("virtual_gpio.log", "a") as f:
            f.write(json.dumps({"actuator": actuator, "value": value, "ts": time.time()}) + "\n")

    def _notify_supervisor(self, actuator: str, risk_score: float):
        """Simulated supervisor push. Replace with real webhook/SMS/Slack call in production."""
        payload = {"actuator": actuator, "risk_score": risk_score, "ts": time.time()}
        logger.info(f"[SUPERVISOR NOTIFY] {payload} -> {SUPERVISOR_WEBHOOK_URL or '(no webhook configured, simulated)'}")
