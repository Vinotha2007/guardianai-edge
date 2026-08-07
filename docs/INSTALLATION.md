# Installation & Setup Guide

## Prerequisites

- Python 3.10+
- Node.js 18+ / npm 9+
- (Optional, for real inference) a webcam, RTSP camera, or sample video file
- (Optional, for edge deployment) an Arm-based board — Raspberry Pi 5, NVIDIA Jetson Orin Nano,
  or any Cortex-A device running Linux

## 1. Clone & environment

```bash
git clone <your-fork-url> guardianai-edge
cd guardianai-edge
```

## 2. Backend setup

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # edit as needed (DB URL, model paths, thresholds)
```

Run the API (this also starts the background monitoring loop):

```bash
uvicorn app.main:app --reload --port 8000
```

- API docs: http://localhost:8000/docs
- WebSocket: ws://localhost:8000/ws

If no camera is attached and no ONNX model file exists at `MODEL_PATH`, the backend automatically
falls back to a **sensor-only simulation loop** — the full API/WebSocket/DB contract still works,
which is what the bundled `guardianai_dashboard_demo.jsx` interactive demo exercises without any
backend at all (self-contained simulation for the pitch/demo).

## 3. Frontend setup

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. Set `VITE_API_BASE` / `VITE_WS_URL` in a `.env` file inside `frontend/`
if the backend isn't on `localhost:8000`.

## 4. Point at a real or recorded video source

Edit `backend/.env`:

```bash
VIDEO_SOURCE=0                      # default webcam
# VIDEO_SOURCE=./datasets/sample.mp4   # recorded video file
# VIDEO_SOURCE=rtsp://user:pass@camera-ip/stream   # IP camera
```

## 5. Train / obtain the detection model

See `docs/DATASET_TRAINING.md` for the full recipe. Quick path using a pretrained COCO YOLOv8n as a
person detector while your custom PPE/fire head trains:

```bash
pip install ultralytics
yolo export model=yolov8n.pt format=onnx opset=12
mv yolov8n.onnx backend/models/guardian_yolov8n_int8.onnx
```

## 6. Database

Defaults to SQLite (zero setup, file-based, fine for a hackathon demo). For PostgreSQL:

```bash
# backend/.env
DATABASE_URL=postgresql://guardian:guardian@localhost:5432/guardianai
```

```bash
docker run -d --name guardian-pg -e POSTGRES_USER=guardian -e POSTGRES_PASSWORD=guardian \
  -e POSTGRES_DB=guardianai -p 5432:5432 postgres:16
```

## 7. Full stack via Docker Compose

```bash
docker compose up --build
```

Brings up backend (`:8000`), frontend (`:5173`), and PostgreSQL (`:5432`) together.

## 8. Edge device deployment (Arm)

See `docs/DEPLOYMENT.md` for the Raspberry Pi / Jetson checklist (cross-compiling ONNX Runtime,
model quantization, systemd service setup, and camera/GPIO wiring notes).

## Troubleshooting

| Symptom | Fix |
|---|---|
| `ModuleNotFoundError: mediapipe` | `pip install mediapipe` — fall detection degrades gracefully without it, but install for full functionality |
| WebSocket shows "RECONNECTING…" forever | Confirm backend is running on the port in `VITE_WS_URL`; check CORS if hosted cross-origin |
| No video in the dashboard | `VIDEO_SOURCE` camera index/RTSP URL is wrong, or no camera attached — the system still runs in sensor-only mode |
| `onnxruntime` import fails on Arm | Use the `onnxruntime` Arm wheel (`pip install onnxruntime` on aarch64 pulls the right build) or build from source per Microsoft's Arm docs |
