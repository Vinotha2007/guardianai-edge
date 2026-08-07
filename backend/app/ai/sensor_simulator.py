"""
sensor_simulator.py — Generates realistic simulated IoT sensor streams so the risk engine can be
demoed/evaluated without real hardware wired up. Each generator does a bounded random walk around
a baseline, with an injectable "spike" mode for demoing anomaly detection during a hackathon pitch.

Swap for a real reader (I2C/MQTT/Modbus client) in production — the SensorReading shape is unchanged.
"""
import random
import time
from dataclasses import dataclass


@dataclass
class SensorReading:
    sensor_type: str
    value: float
    unit: str
    is_anomalous: bool


class BoundedRandomWalk:
    def __init__(self, baseline, lo, hi, step, anomaly_threshold):
        self.value = baseline
        self.lo, self.hi, self.step = lo, hi, step
        self.anomaly_threshold = anomaly_threshold

    def next(self, spike: bool = False) -> float:
        delta = random.uniform(-self.step, self.step)
        if spike:
            delta += self.step * random.uniform(4, 8)
        self.value = max(self.lo, min(self.hi, self.value + delta))
        return self.value

    @property
    def is_anomalous(self) -> bool:
        return self.value > self.anomaly_threshold


class SensorSimulator:
    def __init__(self):
        self.temperature = BoundedRandomWalk(27, 18, 95, 1.0, anomaly_threshold=60)
        self.gas = BoundedRandomWalk(12, 0, 400, 4.0, anomaly_threshold=150)
        self.vibration = BoundedRandomWalk(0.4, 0, 6, 0.25, anomaly_threshold=3.0)
        self.imu_tilt = BoundedRandomWalk(1.0, 0, 25, 0.5, anomaly_threshold=12.0)
        self.gps_drift = BoundedRandomWalk(0.3, 0, 3, 0.15, anomaly_threshold=2.0)

    def read_all(self, spike: dict | None = None) -> list[SensorReading]:
        spike = spike or {}
        readings = [
            SensorReading("temperature", round(self.temperature.next(spike.get("temperature", False)), 1), "°C", self.temperature.is_anomalous),
            SensorReading("gas", round(self.gas.next(spike.get("gas", False)), 1), "ppm", self.gas.is_anomalous),
            SensorReading("vibration", round(self.vibration.next(spike.get("vibration", False)), 2), "g", self.vibration.is_anomalous),
            SensorReading("imu_tilt", round(self.imu_tilt.next(spike.get("imu_tilt", False)), 1), "deg", self.imu_tilt.is_anomalous),
            SensorReading("gps_drift", round(self.gps_drift.next(spike.get("gps_drift", False)), 2), "m", self.gps_drift.is_anomalous),
        ]
        return readings

    def as_dict(self, readings: list[SensorReading]) -> dict:
        return {r.sensor_type: r.value for r in readings}


if __name__ == "__main__":
    sim = SensorSimulator()
    for _ in range(5):
        print([r.__dict__ for r in sim.read_all()])
        time.sleep(1)
