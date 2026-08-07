"""Pydantic schemas for API request/response bodies."""
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List


class IncidentOut(BaseModel):
    id: int
    hazard_type: str
    severity: str
    confidence: float
    risk_score: float
    ai_recommendation: Optional[str] = None
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class IncidentCreate(BaseModel):
    camera_id: Optional[int] = None
    worker_id: Optional[int] = None
    hazard_type: str
    severity: str
    confidence: float
    risk_score: float
    bounding_box: Optional[str] = None
    ai_recommendation: Optional[str] = None


class SensorReadingOut(BaseModel):
    sensor_type: str
    value: float
    unit: str
    is_anomalous: bool
    recorded_at: datetime

    class Config:
        from_attributes = True


class AnalyticsSummary(BaseModel):
    total_incidents: int
    open_incidents: int
    by_hazard_type: dict
    by_severity: dict
    avg_risk_score: float
    current_risk_score: float


class SystemStatusOut(BaseModel):
    edge_device: str
    inference_backend: str
    model_version: str
    fps: float
    cpu_load_pct: float
    inference_latency_ms: float
    cameras_online: int
    websocket_clients: int
