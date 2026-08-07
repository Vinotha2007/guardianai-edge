"""Latest simulated/real sensor readings."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
from .. import models, schemas
from ..database import get_db

router = APIRouter(prefix="/api/sensors", tags=["sensors"])


@router.get("/latest", response_model=List[schemas.SensorReadingOut])
def latest(db: Session = Depends(get_db)):
    sensor_types = ["temperature", "gas", "vibration", "imu_tilt", "gps_drift"]
    out = []
    for st in sensor_types:
        row = db.query(models.SensorReading) \
            .filter(models.SensorReading.sensor_type == st) \
            .order_by(models.SensorReading.recorded_at.desc()).first()
        if row:
            out.append(row)
    return out
