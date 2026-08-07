# API Reference

Base URL: `http://localhost:8000`  ·  Interactive docs: `/docs` (Swagger UI, auto-generated)

## REST endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/` | Service health/info |
| GET | `/api/incidents/?limit=&status=` | List incidents, newest first |
| POST | `/api/incidents/` | Create an incident record |
| PATCH | `/api/incidents/{id}/acknowledge` | Supervisor acknowledges an incident |
| PATCH | `/api/incidents/{id}/resolve` | Mark an incident resolved |
| GET | `/api/analytics/summary` | Aggregated counts by hazard type/severity, avg + current risk |
| GET | `/api/sensors/latest` | Latest reading per simulated sensor type |
| GET | `/api/system/status` | Edge device / inference / connection health |
| GET | `/api/system/uptime` | Backend process uptime |

## WebSocket: `/ws`

Server → client push, JSON messages, three types:

```jsonc
// 1. Telemetry tick (sensors + risk + actuator state) — sent every FRAME_INTERVAL_S
{
  "type": "telemetry",
  "sensors": { "temperature": 28.4, "gas": 14.2, "vibration": 0.5, "imu_tilt": 1.2, "gps_drift": 0.4 },
  "risk_score": 12.3,
  "risk_level": "nominal",
  "actuators": { "alarm": false, "machine_shutdown": false, "evacuation_broadcast": false },
  "frame_processed": true,
  "timestamp": "2026-08-06T10:15:00Z"
}

// 2. New hazard alert — sent whenever a detection creates a new incident
{
  "type": "alert",
  "hazard_type": "no_helmet",
  "severity": "high",
  "confidence": 0.87,
  "message": "Warning. Worker without helmet detected in the monitored zone.",
  "recommendation": "Halt zone access; dispatch PPE reminder to worker badge ID; log for safety briefing.",
  "timestamp": "2026-08-06T10:15:02Z"
}

// 3. Actuator state change (also embedded in telemetry, sent standalone for immediacy)
{
  "type": "actuator_update",
  "state": { "alarm": true, "machine_shutdown": false, "evacuation_broadcast": false,
             "last_triggered_by_risk_score": 41.0, "last_updated": 1770000000.0 }
}
```
