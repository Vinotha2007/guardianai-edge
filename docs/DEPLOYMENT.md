# Deployment Plan

## 1. Deployment targets

| Environment | Purpose | Notes |
|---|---|---|
| Local dev | Hackathon build/demo | SQLite, single camera, `uvicorn --reload` |
| Arm edge box (Raspberry Pi 5 / Jetson Orin Nano / industrial Arm PC) | Real deployment | ONNX Runtime INT8, local speaker for voice alerts, GPIO for actuators |
| Cloud/on-prem server | Multi-site aggregation dashboard | PostgreSQL, Redis-backed WebSocket hub, TLS termination |

## 2. Single-site edge deployment checklist

1. Flash Arm Linux image (Raspberry Pi OS 64-bit / Jetson Linux) on the edge board.
2. Install Python 3.10+, then `pip install -r backend/requirements.txt` (`onnxruntime` publishes
   aarch64 wheels — no cross-compilation needed on modern boards).
3. Copy the quantized `guardian_yolov8n_int8.onnx` to `backend/models/`.
4. Wire actuator outputs: replace `ActuatorController._drive_physical_output()` with GPIO writes
   (`RPi.GPIO` / Jetson `Jetson.GPIO`) mapped to relay channels for siren, e-stop relay, and PA
   trigger.
5. Set `VIDEO_SOURCE` to the local camera index or RTSP URL of the factory camera(s).
6. Run the backend as a `systemd` service so it survives reboots/power cycles:

```ini
# /etc/systemd/system/guardianai.service
[Unit]
Description=GuardianAI Edge
After=network.target

[Service]
WorkingDirectory=/opt/guardianai-edge/backend
ExecStart=/opt/guardianai-edge/backend/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
Restart=always
EnvironmentFile=/opt/guardianai-edge/backend/.env

[Install]
WantedBy=multi-user.target
```

7. Serve the built frontend (`npm run build` → static files) via nginx on the same box, or host it
   centrally and point `VITE_WS_URL` at the edge box's LAN/VPN address.

## 3. Multi-site / scaled deployment

- Each site runs its own edge node (steps above) and pushes incidents to a **central PostgreSQL**
  instance (swap `DATABASE_URL`) instead of local SQLite.
- Replace the in-memory `ConnectionManager` with a **Redis pub/sub**-backed hub so a central
  dashboard can subscribe to events from every site's edge node without a direct WebSocket per
  camera.
- Put the central FastAPI aggregator behind a load balancer (nginx/Traefik) with TLS; edge nodes
  connect outbound only (no inbound firewall holes needed at the factory).

## 4. Reliability & safety considerations

- **Fail-safe default**: if the edge node loses power or crashes, actuator outputs should default
  to their *safe* state at the hardware level (e.g. relay wired normally-open for shutdown so "no
  power" = "machine stays stopped" rather than "always running"), not rely on software to leave
  things safe.
- **Offline-first**: voice alerts (`pyttsx3`) and actuator logic run entirely on-device — no cloud
  round trip is on the critical path from detection to alarm/shutdown.
- **Audit trail**: every actuator transition is written to `ActuatorEvent` with the risk score that
  caused it, for post-incident review and regulatory compliance.

## 5. Monitoring & observability

- `/api/system/status` exposes FPS, inference latency, CPU load, and WebSocket client count —
  wire this into Prometheus/Grafana for fleet-wide health monitoring across many edge nodes.
- Log rotation for `virtual_gpio.log` / application logs via standard `logrotate`.
