from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import ResponseAction, ResponseDecisionEnum, User
from app.schemas.schemas import ResponseActionOut, ResponseDecisionRequest
from app.security.auth import get_current_user, require_analyst_or_admin
from app.services.audit_service import record_audit_event
from app.services.response_service import execute_simulated_response

router = APIRouter(prefix="/api/responses", tags=["responses"])


@router.get("", response_model=List[ResponseActionOut])
def list_responses(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(ResponseAction).order_by(ResponseAction.created_at.desc()).all()


@router.get("/incident/{incident_id}", response_model=List[ResponseActionOut])
def list_responses_for_incident(incident_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(ResponseAction).filter(ResponseAction.incident_id == incident_id).order_by(
        ResponseAction.created_at.desc()).all()


@router.put("/{response_id}/decision", response_model=ResponseActionOut)
def decide_response(response_id: str, payload: ResponseDecisionRequest, db: Session = Depends(get_db),
                     user: User = Depends(require_analyst_or_admin)):
    response = db.query(ResponseAction).filter(ResponseAction.id == response_id).first()
    if not response:
        raise HTTPException(status_code=404, detail="Response action not found")
    if payload.decision not in ResponseDecisionEnum.__members__:
        raise HTTPException(status_code=400, detail="Invalid decision")

    from datetime import datetime, timezone
    response.decision = ResponseDecisionEnum(payload.decision)
    response.decided_by = user.id
    response.decided_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(response)

    record_audit_event(db, event="RESPONSE_DECISION", action=payload.decision, user=user,
                        metadata={"response_id": response.id, "incident_id": response.incident_id})

    if payload.decision == "APPROVED":
        response = execute_simulated_response(db, response)
        record_audit_event(db, event="RESPONSE_EXECUTED", action=response.action_type, user=user,
                            metadata={"response_id": response.id, "incident_id": response.incident_id,
                                      "simulated": True})

    return response
