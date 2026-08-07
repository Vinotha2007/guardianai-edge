"""
ORM models. See docs/ER_DIAGRAM.md for the entity-relationship diagram this maps to.
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base


class Camera(Base):
    __tablename__ = "cameras"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    zone = Column(String(120), nullable=False)          # e.g. "Assembly Bay 3"
    stream_url = Column(String(500), nullable=True)      # RTSP/file path/webcam index
    is_active = Column(Boolean, default=True)
    geofence_polygon = Column(Text, nullable=True)        # JSON-encoded pixel polygon for restricted zones
    created_at = Column(DateTime, default=datetime.utcnow)

    incidents = relationship("Incident", back_populates="camera")


class Worker(Base):
    __tablename__ = "workers"
    id = Column(Integer, primary_key=True, index=True)
    badge_id = Column(String(50), unique=True, nullable=False)
    name = Column(String(120), nullable=False)
    role = Column(String(120), nullable=True)
    authorized_zones = Column(Text, nullable=True)        # JSON list of zone names


class Incident(Base):
    __tablename__ = "incidents"
    id = Column(Integer, primary_key=True, index=True)
    camera_id = Column(Integer, ForeignKey("cameras.id"), nullable=True)
    worker_id = Column(Integer, ForeignKey("workers.id"), nullable=True)
    hazard_type = Column(String(50), nullable=False)      # no_helmet, no_vest, fall, fire, smoke, intrusion, machine
    severity = Column(String(20), nullable=False)         # low, medium, high, critical
    confidence = Column(Float, nullable=False)
    risk_score = Column(Float, nullable=False)
    bounding_box = Column(Text, nullable=True)            # JSON [x,y,w,h] in normalized coords
    frame_snapshot_path = Column(String(500), nullable=True)
    ai_recommendation = Column(Text, nullable=True)
    status = Column(String(20), default="open")           # open, acknowledged, resolved
    created_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)

    camera = relationship("Camera", back_populates="incidents")
    alerts = relationship("Alert", back_populates="incident")


class Alert(Base):
    __tablename__ = "alerts"
    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(Integer, ForeignKey("incidents.id"), nullable=False)
    channel = Column(String(30), nullable=False)          # dashboard, voice, webhook, sms_sim
    recipient = Column(String(120), nullable=True)        # supervisor name/handle
    acknowledged = Column(Boolean, default=False)
    sent_at = Column(DateTime, default=datetime.utcnow)
    acknowledged_at = Column(DateTime, nullable=True)

    incident = relationship("Incident", back_populates="alerts")


class SensorReading(Base):
    __tablename__ = "sensor_readings"
    id = Column(Integer, primary_key=True, index=True)
    camera_id = Column(Integer, ForeignKey("cameras.id"), nullable=True)
    sensor_type = Column(String(30), nullable=False)      # temperature, gas, vibration, gps, imu
    value = Column(Float, nullable=False)
    unit = Column(String(20), nullable=False)
    is_anomalous = Column(Boolean, default=False)
    recorded_at = Column(DateTime, default=datetime.utcnow)


class ActuatorEvent(Base):
    """Log of Physical AI actions taken autonomously — the audit trail for actuation."""
    __tablename__ = "actuator_events"
    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(Integer, ForeignKey("incidents.id"), nullable=True)
    actuator = Column(String(50), nullable=False)          # alarm, machine_shutdown, evacuation_broadcast
    action = Column(String(20), nullable=False)             # triggered, reset
    triggered_by_risk_score = Column(Float, nullable=True)
    triggered_at = Column(DateTime, default=datetime.utcnow)
