"""Aggregated analytics for the dashboard charts."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from .. import models, schemas
from ..database import get_db

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/summary", response_model=schemas.AnalyticsSummary)
def summary(db: Session = Depends(get_db)):
    total = db.query(models.Incident).count()
    open_count = db.query(models.Incident).filter(models.Incident.status == "open").count()

    by_type_rows = db.query(models.Incident.hazard_type, func.count(models.Incident.id)) \
        .group_by(models.Incident.hazard_type).all()
    by_sev_rows = db.query(models.Incident.severity, func.count(models.Incident.id)) \
        .group_by(models.Incident.severity).all()

    avg_risk = db.query(func.avg(models.Incident.risk_score)).scalar() or 0.0
    last = db.query(models.Incident).order_by(models.Incident.created_at.desc()).first()

    return schemas.AnalyticsSummary(
        total_incidents=total,
        open_incidents=open_count,
        by_hazard_type=dict(by_type_rows),
        by_severity=dict(by_sev_rows),
        avg_risk_score=round(float(avg_risk), 1),
        current_risk_score=last.risk_score if last else 0.0,
    )
