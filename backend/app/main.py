"""
main.py — GuardianAI Edge FastAPI entrypoint.

Wires together:
  - REST routers (incidents, analytics, sensors, system)
  - a WebSocket endpoint (/ws) pushing live detection/sensor/actuator/alert events
  - a background asyncio task that pulls frames from a camera source (webcam / RTSP / video file),
    runs the GuardianPipeline, fuses with simulated sensors via risk_engine, drives actuators,
    persists incidents, and broadcasts everything to connected dashboards in real time.

Run: uvicorn app.main:app --reload --port 8000
"""
import os
import time
import json
import asyncio
import logging
from datetime import datetime

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from .database import init_db, SessionLocal
from . import models
from .websocket_manager import manager
from .routers import incidents, analytics, sensors, system
from .ai.risk_engine import assess
from .ai.actuator_controller import ActuatorController
from .ai.sensor_simulator import SensorSimulator
from .ai.voice_alert import build_phrase

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("guardianai.main")

app = FastAPI(title="GuardianAI Edge", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten to the dashboard origin in production
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(incidents.router)
app.include_router(analytics.router)
app.include_router(sensors.router)
app.include_router(system.router)

actuators = ActuatorController(broadcast_fn=lambda payload: asyncio.create_task(manager.broadcast(payload)))
sensor_sim = SensorSimulator()

VIDEO_SOURCE = os.getenv("VIDEO_SOURCE", "0")  # "0" = default webcam, or path to a video file / RTSP URL
FRAME_INTERVAL_S = float(os.getenv("FRAME_INTERVAL_S", "0.5"))


@app.on_event("startup")
async def on_startup():
    init_db()
    logger.info("GuardianAI Edge backend started. DB initialized.")
    asyncio.create_task(monitoring_loop())


async def monitoring_loop():
    """
    Background task: perception -> risk fusion -> actuation -> persistence -> broadcast.
    Uses the real GuardianPipeline when OpenCV/model files are available; otherwise runs in
    'sensor-only' mode so the API/WebSocket contract is demoable even without a camera attached.
    """
    pipeline = None
    cap = None
    try:
        import cv2
        from .ai.detector import GuardianPipeline
        pipeline = GuardianPipeline()
        source = int(VIDEO_SOURCE) if VIDEO_SOURCE.isdigit() else VIDEO_SOURCE
        cap = cv2.VideoCapture(source)
        if not cap.isOpened():
            logger.warning("No camera/video source available — running sensor-only simulation loop.")
            cap = None
    except Exception as e:
        logger.warning(f"Vision pipeline unavailable ({e}) — running sensor-only simulation loop.")

    while True:
        detections = []
        frame_ok = False
        if cap is not None:
            frame_ok, frame = cap.read()
            if frame_ok:
                try:
                    detections = pipeline.infer(frame)
                except Exception as e:
                    logger.error(f"inference error: {e}")

        readings = sensor_sim.read_all()
        sensor_dict = sensor_sim.as_dict(readings)
        risk = assess(detections, sensor_dict)
        actuator_state = actuators.apply(risk)

        db = SessionLocal()
        try:
            for r in readings:
                db.add(models.SensorReading(
                    sensor_type=r.sensor_type, value=r.value, unit=r.unit, is_anomalous=r.is_anomalous,
                ))
            for d in detections:
                incident = models.Incident(
                    hazard_type=d.hazard_type, severity=d.severity, confidence=d.confidence,
                    risk_score=risk.score, bounding_box=json.dumps(d.bbox),
                    ai_recommendation=risk.recommendation, status="open",
                )
                db.add(incident)
                db.flush()
                db.add(models.Alert(incident_id=incident.id, channel="dashboard"))
                await manager.broadcast({
                    "type": "alert",
                    "hazard_type": d.hazard_type,
                    "severity": d.severity,
                    "confidence": d.confidence,
                    "message": build_phrase(d.hazard_type),
                    "recommendation": risk.recommendation,
                    "timestamp": datetime.utcnow().isoformat(),
                })
            db.commit()
        finally:
            db.close()

        await manager.broadcast({
            "type": "telemetry",
            "sensors": sensor_dict,
            "risk_score": risk.score,
            "risk_level": risk.level,
            "actuators": {
                "alarm": actuator_state.alarm,
                "machine_shutdown": actuator_state.machine_shutdown,
                "evacuation_broadcast": actuator_state.evacuation_broadcast,
            },
            "frame_processed": frame_ok,
            "timestamp": datetime.utcnow().isoformat(),
        })

        await asyncio.sleep(FRAME_INTERVAL_S)


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # Dashboard -> server messages (e.g. manual actuator reset, ack) could be handled here.
            await websocket.receive_text()
    except WebSocketDisconnect:
        await manager.disconnect(websocket)


@app.get("/")
def root():
    return {"service": "GuardianAI Edge", "status": "online", "docs": "/docs"}
