import json
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import Incident, IncidentDecisionEnum, IncidentStatusEnum, User
from app.schemas.schemas import IncidentSummaryOut, IncidentDetailOut, IncidentDecisionUpdate
from app.security.auth import get_current_user, require_analyst_or_admin
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/api/incidents", tags=["incidents"])


@router.get("", response_model=List[IncidentSummaryOut])
def list_incidents(status: str = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = db.query(Incident)
    if status:
        q = q.filter(Incident.status == status)
    return q.order_by(Incident.created_at.desc()).all()


def _to_detail(incident: Incident) -> dict:
    return {
        "id": incident.id,
        "created_at": incident.created_at,
        "updated_at": incident.updated_at,
        "title": incident.title,
        "attack_category": incident.attack_category,
        "severity": incident.severity.value if hasattr(incident.severity, "value") else incident.severity,
        "risk_score": incident.risk_score,
        "risk_factors": json.loads(incident.risk_factors_json or "[]"),
        "status": incident.status.value if hasattr(incident.status, "value") else incident.status,
        "decision": incident.decision.value if hasattr(incident.decision, "value") else incident.decision,
        "correlation_reason": incident.correlation_reason,
        "source_ip": incident.source_ip,
        "target": incident.target,
        "time_window_start": incident.time_window_start,
        "time_window_end": incident.time_window_end,
        "attack_story": json.loads(incident.attack_story_json or "[]"),
        "ai_analysis": json.loads(incident.ai_analysis_json) if incident.ai_analysis_json else None,
        "ai_source": incident.ai_source,
        "recommendation": json.loads(incident.recommendation_json) if incident.recommendation_json else None,
    }


@router.get("/{incident_id}", response_model=IncidentDetailOut)
def get_incident(incident_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    return _to_detail(incident)


@router.put("/{incident_id}/decision", response_model=IncidentDetailOut)
def update_decision(incident_id: str, payload: IncidentDecisionUpdate, db: Session = Depends(get_db),
                     user: User = Depends(require_analyst_or_admin)):
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    if payload.decision not in IncidentDecisionEnum.__members__:
        raise HTTPException(status_code=400, detail="Invalid decision value")

    incident.decision = IncidentDecisionEnum(payload.decision)
    if payload.decision == "FALSE_POSITIVE":
        incident.status = IncidentStatusEnum.RESOLVED
    db.commit()
    db.refresh(incident)

    record_audit_event(db, event="INCIDENT_DECISION_RECORDED", action=payload.decision, user=user,
                        metadata={"incident_id": incident.id})
    return _to_detail(incident)
