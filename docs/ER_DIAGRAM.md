# Entity–Relationship Diagram

```mermaid
erDiagram
    CAMERA ||--o{ INCIDENT : observes
    CAMERA ||--o{ SENSOR_READING : "co-located with"
    WORKER ||--o{ INCIDENT : "involved in"
    INCIDENT ||--o{ ALERT : triggers
    INCIDENT ||--o{ ACTUATOR_EVENT : causes

    CAMERA {
        int id PK
        string name
        string zone
        string stream_url
        bool is_active
        text geofence_polygon
        datetime created_at
    }

    WORKER {
        int id PK
        string badge_id UK
        string name
        string role
        text authorized_zones
    }

    INCIDENT {
        int id PK
        int camera_id FK
        int worker_id FK
        string hazard_type
        string severity
        float confidence
        float risk_score
        text bounding_box
        string frame_snapshot_path
        text ai_recommendation
        string status
        datetime created_at
        datetime resolved_at
    }

    ALERT {
        int id PK
        int incident_id FK
        string channel
        string recipient
        bool acknowledged
        datetime sent_at
        datetime acknowledged_at
    }

    SENSOR_READING {
        int id PK
        int camera_id FK
        string sensor_type
        float value
        string unit
        bool is_anomalous
        datetime recorded_at
    }

    ACTUATOR_EVENT {
        int id PK
        int incident_id FK
        string actuator
        string action
        float triggered_by_risk_score
        datetime triggered_at
    }
```

## Notes

- `Incident.hazard_type` ∈ {`no_helmet`, `no_vest`, `fall`, `fire`, `smoke`, `intrusion`, `machine`}
- `Incident.severity` ∈ {`low`, `medium`, `high`, `critical`}
- `Incident.status` ∈ {`open`, `acknowledged`, `resolved`} — supervisor-driven state transitions
- `Alert.channel` ∈ {`dashboard`, `voice`, `webhook`, `sms_sim`} — one incident can fan out to several
  channels, each logged as its own row for audit/acknowledgement tracking
- `ActuatorEvent` is the audit trail for autonomous physical actions — every trigger/reset of alarm,
  machine_shutdown, or evacuation_broadcast is recorded with the risk score that caused it, which is
  what makes the "Physical AI" action loop reviewable after the fact (a hard requirement for any
  real industrial safety system).
- `Camera.geofence_polygon` stores a JSON-encoded normalized polygon used by `GeofenceChecker` for
  unauthorized-zone-entry detection.
