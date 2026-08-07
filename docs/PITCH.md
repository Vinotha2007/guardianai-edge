# Hackathon Pitch — GuardianAI Edge

## The problem

Industrial workplaces still lose people to preventable incidents: falls, missing PPE, fire, machine
malfunction, unauthorized access to hazardous zones. Monitoring today is either **reactive** (a
human watches a bank of CCTV screens and misses things — vigilance decays after ~20 minutes) or
**absent** (no one is watching at all outside a control room). By the time an incident is noticed,
seconds that matter for a fall or a fire have already passed.

## The insight

Safety isn't a single-sensor problem. A helmet-detection camera alone gives false confidence — it
says nothing about rising gas concentration or an anomalous machine vibration two meters away.
Real safety officers reason across *multiple simultaneous signals*. GuardianAI Edge encodes that
same multi-signal reasoning into a risk engine, and — critically — **acts on the conclusion**
instead of just displaying it.

## What we built

GuardianAI Edge is a Physical AI safety system that:
1. **Sees** — YOLOv8 + MediaPipe + OpenCV detect PPE violations, falls, fire, smoke, unauthorized
   entry, and machine anomalies from live or recorded video.
2. **Senses** — fuses that with simulated environmental sensors (temperature, gas, vibration,
   GPS/IMU) for a fuller risk picture than vision alone.
3. **Reasons** — a weighted risk engine turns raw detections into one 0–100 composite score and a
   plain-language recommendation, escalating the way a trained safety officer would.
4. **Acts** — autonomously triggers a siren/strobe, simulates an emergency machine shutdown, and
   pushes an evacuation broadcast, all logged for audit — no human has to be watching for the
   *first* response to happen.
5. **Reports** — a live command-center dashboard shows the camera feed, real-time analytics,
   incident log, sensor telemetry, and system health, so the human supervisor stays in the loop for
   everything after that first automated response.

## Why it's award-worthy Physical AI (not just a CV demo)

- **Closes the loop**: perception → reasoning → *actuation*, not perception → dashboard. The
  `ActuatorController` abstraction is built to swap simulated GPIO for real relays/PLC writes with
  zero change to the reasoning layer above it.
- **Multi-modal fusion**: vision + simulated IoT sensors combine into one score, which is closer to
  how real industrial safety systems (and real safety officers) actually work than a single-model
  demo.
- **Edge-first, not cloud-dependent**: runs on Arm hardware via quantized ONNX Runtime, with local
  voice alerts — the critical detect-to-alarm path never needs an internet connection, which matters
  in a factory basement with poor connectivity.
- **Auditable by design**: every autonomous action is logged with the risk score that triggered it
  — a hard requirement for any system that's allowed to shut down real machinery.

## Real-world impact

- Cuts incident response time from "whenever someone happens to look at the camera" to sub-second.
- Makes continuous, fatigue-free PPE compliance monitoring feasible at a cost (a Raspberry Pi–class
  board + camera) that's realistic for small and mid-size manufacturers, not just large plants that
  can afford enterprise safety suites.
- The audit trail (every detection, every actuation, every acknowledgement) turns safety monitoring
  from a compliance checkbox into a continuously improving feedback loop.

## Scalability

Single edge node → single camera today; the architecture (stateless FastAPI, swappable SQLite→
PostgreSQL, in-memory→Redis WebSocket hub) is designed to scale to a multi-camera, multi-site fleet
feeding one central dashboard without changing the core detection/reasoning/actuation code.

## What's next

- Expand the risk engine with a learned model (replacing hand-tuned weights) trained on labeled
  incident outcomes.
- Add worker re-identification (privacy-preserving, on-device) to route PPE alerts to the specific
  worker's badge/wearable rather than a general zone alert.
- Integrate with real PLC/SCADA systems for genuine machine e-stop control in a pilot deployment.
