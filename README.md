# GuardianAI Edge
### Autonomous Industrial Safety & Emergency Response System — Physical AI Hackathon Project

GuardianAI Edge watches an industrial workplace through live or recorded camera feeds, fuses that with
simulated IoT sensor data (temperature, gas, vibration, GPS/IMU), and closes the loop from **perception →
risk reasoning → physical action** — triggering alarms, simulated emergency shutdowns, and evacuation
broadcasts without waiting for a human in the loop.

> Full docs: see `/docs`. Interactive UI demo: `guardianai_dashboard_demo.jsx` (open as a Claude Artifact
> or `npm run dev` inside `/frontend`).

## Why this is Physical AI, not just CV

A vision model that prints "no helmet detected" to a log is a classifier. GuardianAI Edge closes the
perception-to-actuation loop: detections and sensor readings feed a **risk engine** that outputs a 0–100
composite score, which autonomously drives **virtual actuators** — siren/strobe, machine e-stop relay,
evacuation broadcast — the same interfaces a real PLC/relay board or robot controller would expose. Swap
the `ActuatorController` HTTP/GPIO stub for real hardware and the software stack does not change.

## Core capabilities

| Capability | How |
|---|---|
| PPE compliance (helmet / vest) | YOLOv8n object detector, custom-trained head/vest classes |
| Fall detection | MediaPipe Pose → torso angle + vertical velocity heuristic |
| Fire / smoke detection | YOLOv8n fire-smoke model + OpenCV HSV color/motion fallback |
| Unauthorized zone entry | Polygon geofence in pixel space + person-class tracking (ByteTrack) |
| Machine anomaly | Simulated vibration sensor stream + rolling z-score anomaly detector |
| Risk scoring | Weighted severity fusion across vision + sensor channels (see `docs/ARCHITECTURE.md`) |
| Alerts | Visual (dashboard), audio (browser TTS / edge speaker), supervisor push (WebSocket + webhook) |
| Actuation | Simulated alarm, e-stop, evacuation broadcast via `ActuatorController` |
| Dashboard | React + Tailwind, live video, analytics, incident log, system status |
| Edge deployment | ONNX Runtime / TFLite / ExecuTorch export, quantized INT8, Arm (Cortex-A/Jetson/RPi) target |

## Stack

- **Frontend:** React 18 + Vite + Tailwind CSS + Recharts + WebSocket client
- **Backend:** FastAPI (Python) + Uvicorn + WebSockets, SQLAlchemy ORM
- **AI/CV:** YOLOv8 (Ultralytics) → ONNX export, OpenCV, MediaPipe, NumPy
- **Edge runtime:** ONNX Runtime (primary), TensorFlow Lite / ExecuTorch (alternate export targets)
- **Database:** SQLite (dev) / PostgreSQL (prod) — same SQLAlchemy models
- **Realtime transport:** WebSockets (video-derived events + sensor stream + alerts)

## Repository layout

```
guardianai-edge/
├── backend/                # FastAPI service
│   ├── app/
│   │   ├── main.py         # app entrypoint, WebSocket hub
│   │   ├── database.py     # SQLAlchemy engine/session
│   │   ├── models.py       # ORM models (Incident, Alert, SensorReading, Camera, Worker)
│   │   ├── schemas.py      # Pydantic request/response schemas
│   │   ├── websocket_manager.py
│   │   ├── ai/
│   │   │   ├── detector.py         # YOLO/OpenCV/MediaPipe inference wrapper
│   │   │   ├── risk_engine.py      # composite risk scoring
│   │   │   ├── actuator_controller.py  # Physical AI action layer (alarm/shutdown/evac)
│   │   │   ├── sensor_simulator.py # simulated temp/gas/vibration/GPS/IMU stream
│   │   │   └── voice_alert.py      # TTS alert generation
│   │   └── routers/
│   │       ├── incidents.py
│   │       ├── analytics.py
│   │       ├── sensors.py
│   │       └── system.py
│   └── requirements.txt
├── frontend/                # React + Tailwind dashboard
│   ├── src/
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   ├── index.css
│   │   └── components/
│   │       ├── LiveVideoFeed.jsx
│   │       ├── AlertPanel.jsx
│   │       ├── IncidentLog.jsx
│   │       ├── AnalyticsCharts.jsx
│   │       ├── SensorPanel.jsx
│   │       └── SystemStatus.jsx
│   ├── package.json
│   ├── tailwind.config.js
│   └── index.html
├── models/                  # trained weights + ONNX/TFLite exports (git-ignored, see docs)
├── datasets/                # dataset prep scripts + annotation format notes
├── docs/                    # architecture, ER diagram, deployment, pitch, install guide
└── docker-compose.yml
```

## Quick start

```bash
# 1. Backend
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# 2. Frontend
cd frontend
npm install
npm run dev   # http://localhost:5173

# 3. (optional) full stack via Docker
docker compose up --build
```

See `docs/INSTALLATION.md` for the full setup including model export and edge deployment.

## Hackathon pitch (short form)

Industrial sites lose workers to preventable incidents — falls, PPE non-compliance, fire, machine
mishaps — because monitoring is reactive: a human watches a bank of screens, or worse, no one does.
GuardianAI Edge puts a Physical AI safety officer on every camera: it sees, reasons about *combined*
risk (vision + sensors, not vision alone), and **acts** — sounding alarms, cutting power to a runaway
machine, pushing an evacuation broadcast — in under a second, on hardware cheap enough to bolt to a
factory pillar. See `docs/PITCH.md` for the full narrative and `docs/ARCHITECTURE.md` for the system design.
