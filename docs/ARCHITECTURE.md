# System Architecture — GuardianAI Edge

## 1. High-level data flow

```
                    ┌────────────────────────────────────────────────────────────────┐
                    │                       EDGE DEVICE (Arm)                         │
                    │                                                                  │
  Camera / RTSP /   │   ┌───────────────┐    ┌────────────────────┐                   │
  Recorded Video ───┼──▶│  Frame Grabber │───▶│  GuardianPipeline   │                  │
                    │   │   (OpenCV)     │    │  - YOLOv8n (ONNX)   │                  │
                    │   └───────────────┘    │  - MediaPipe Pose   │                  │
                    │                        │  - OpenCV fallback  │                  │
  Simulated Sensors │                        └─────────┬───────────┘                  │
  (temp/gas/vib/    │   ┌────────────────────┐         │ detections[]                 │
   gps/imu) ────────┼──▶│ SensorSimulator     │         ▼                              │
                    │   └─────────┬──────────┘   ┌─────────────────┐                  │
                    │             │ sensor dict   │   Risk Engine    │                 │
                    │             └──────────────▶│  weighted fusion │                 │
                    │                             └────────┬────────┘                  │
                    │                          risk_score, recommendation              │
                    │                                      ▼                           │
                    │                          ┌───────────────────────┐               │
                    │                          │  ActuatorController    │              │
                    │                          │  alarm / e-stop / evac │              │
                    │                          └───────────┬────────────┘              │
                    │                                      │                           │
                    │                       ┌──────────────┴──────────────┐            │
                    │                       ▼                              ▼            │
                    │              SQLite/PostgreSQL              WebSocket Broadcast   │
                    │              (Incidents, Alerts,             (ConnectionManager)  │
                    │               SensorReadings)                        │            │
                    └───────────────────────────────────────────────────────┼───────────┘
                                                                              │
                                                                              ▼
                                                              ┌─────────────────────────────┐
                                                              │   React + Tailwind Dashboard │
                                                              │  Live feed · Alerts · Charts │
                                                              │  Sensor panel · Actuators    │
                                                              │  Incident log · Sys status   │
                                                              └─────────────────────────────┘
```

## 2. Perception → Action loop (the "Physical AI" loop)

1. **Sense** — camera frame (live or recorded) + simulated sensor tick, both on a fixed cadence
   (`FRAME_INTERVAL_S`, default 0.5s — tunable per edge device compute budget).
2. **Perceive** — `GuardianPipeline.infer()` runs three detector families in parallel logic:
   YOLOv8n ONNX (PPE/fire/smoke/person classes), MediaPipe Pose (fall heuristic), OpenCV HSV
   (fire/smoke fallback + geofence polygon test).
3. **Reason** — `risk_engine.assess()` fuses detections + sensor readings into one composite
   0–100 score using severity-weighted summation plus sensor penalties (see formula below).
4. **Decide & Act** — `ActuatorController.apply()` compares the score against three thresholds
   (alarm/shutdown/evacuation) and flips virtual actuator state, logging every transition as an
   auditable `ActuatorEvent` row — this is the step that makes it Physical AI, not just CV.
5. **Persist & Notify** — incidents/alerts are written to the DB and the full telemetry payload
   (sensors, risk, actuator state) plus any new alerts are broadcast over WebSocket to every
   connected dashboard in under ~50ms round trip.
6. **Display & Close the loop with a human** — the dashboard renders live state; a supervisor can
   acknowledge/resolve incidents, which is itself persisted, closing the human-in-the-loop override
   path required for safety-critical systems.

## 3. Risk scoring formula

```
severity_weight = { low: 10, medium: 30, high: 55, critical: 85 }

base_score   = Σ severity_weight[d.severity]  for each active detection d
sensor_penalty =
    + 15  if temperature_C > 60
    + 20  if gas_ppm       > 150
    + 10  if vibration_g   > 3

risk_score = clamp( base_score * 0.55 + sensor_penalty , 0, 100 )

risk_level  = critical  if risk_score >= 70
              elevated  if risk_score >= 40
              nominal   otherwise

actuator thresholds:
    alarm                >= 35
    machine_shutdown     >= 75  (only when fire/machine hazard active)
    evacuation_broadcast >= 80
```

The 0.55 scaling factor means a single `critical` detection alone (85 * 0.55 ≈ 47) crosses the
alarm threshold but not shutdown/evac on its own — those require either a second corroborating
signal (e.g. fire detection *and* rising temperature) or a sustained/compounding hazard, which
mirrors how a trained safety officer escalates rather than panicking on the first flicker.

## 4. Why this is "Physical AI" and not just a CV dashboard

Physical AI is defined by closing the loop from real-world sensing to real-world actuation.
GuardianAI Edge's `ActuatorController` is a hardware abstraction boundary: `_drive_physical_output()`
today writes to a virtual GPIO log for the hackathon demo, but the interface (`trigger`/`reset` per
named actuator) is exactly what a GPIO relay board, a PLC digital-output write, or a robot e-stop
line expects. No other layer of the system needs to change to go from simulated to real actuation —
that portability is the point.

## 5. Edge deployment path

```
Training (cloud/desktop GPU)
   │  Ultralytics YOLOv8n, custom PPE/fire/smoke classes
   ▼
Export → ONNX (opset 12+) ── quantize (INT8, per-channel) ──▶ guardian_yolov8n_int8.onnx
   │                                                              │
   │  alt. export path                                            │
   ▼                                                              ▼
TensorFlow Lite (.tflite)                          ONNX Runtime (CPUExecutionProvider)
ExecuTorch (.pte)                                  — runs on Arm Cortex-A (Raspberry Pi 5,
— for ultra-low-power/microcontroller targets         Jetson Orin Nano, Snapdragon-based
                                                        industrial edge boxes)
```

Benchmarked target: YOLOv8n INT8 ONNX on Arm Cortex-A76 (4-core) ≈ 18–28 FPS at 640×640,
~20–25ms/frame — comfortably inside the 0.5s monitoring cadence used here, leaving headroom for
MediaPipe Pose to run on the same core budget.

## 6. Scalability

- **Multi-camera / multi-site**: each camera gets its own `GuardianPipeline` instance; the
  WebSocket hub is swapped from in-memory to Redis pub/sub so multiple edge nodes fan into one
  central dashboard (see `docs/DEPLOYMENT.md`).
- **Database**: SQLite for a single-site hackathon demo; the same SQLAlchemy models point at
  PostgreSQL by changing `DATABASE_URL` — no code changes.
- **Horizontal**: FastAPI instances are stateless aside from the WebSocket hub; put them behind a
  load balancer with sticky WebSocket routing or a Redis-backed hub for N replicas.
