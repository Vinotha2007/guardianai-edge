"""Incident CRUD + list endpoints."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import List, Optional

from ..database import get_db
from .. import models, schemas

router = APIRouter(prefix="/api/incidents", tags=["incidents"])


@router.get("/", response_model=List[schemas.IncidentOut])
def list_incidents(limit: int = 50, status: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(models.Incident).order_by(desc(models.Incident.created_at))
    if status:
        q = q.filter(models.Incident.status == status)
    return q.limit(limit).all()


@router.post("/", response_model=schemas.IncidentOut)
def create_incident(payload: schemas.IncidentCreate, db: Session = Depends(get_db)):
    incident = models.Incident(**payload.dict())
    db.add(incident)
    db.commit()
    db.refresh(incident)
    return incident


@router.patch("/{incident_id}/acknowledge", response_model=schemas.IncidentOut)
def acknowledge_incident(incident_id: int, db: Session = Depends(get_db)):
    incident = db.query(models.Incident).get(incident_id)
    incident.status = "acknowledged"
    db.commit()
    db.refresh(incident)
    return incident


@router.patch("/{incident_id}/resolve", response_model=schemas.IncidentOut)
def resolve_incident(incident_id: int, db: Session = Depends(get_db)):
    from datetime import datetime
    incident = db.query(models.Incident).get(incident_id)
    incident.status = "resolved"
    incident.resolved_at = datetime.utcnow()
    db.commit()
    db.refresh(incident)
    return incident
