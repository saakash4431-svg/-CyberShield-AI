from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import (
    SecurityEvent, Alert, Incident, IncidentEvidence, ResponseAction, User
)
from app.security.auth import get_current_user, require_analyst_or_admin
from app.services.audit_service import record_audit_event
from app.detection.scenarios import generate_full_demo_dataset
from app.detection.engine import detect_alerts_for_events, correlate_alerts_into_incidents
from app.services.incident_service import enrich_incident, create_pending_response_action

router = APIRouter(prefix="/api/demo", tags=["demo"])


@router.post("/load")
async def load_demo_data(db: Session = Depends(get_db), user: User = Depends(require_analyst_or_admin)):
    existing_demo_events = db.query(SecurityEvent).filter(SecurityEvent.is_demo_data == True).count()  # noqa: E712
    if existing_demo_events > 0:
        return {
            "status": "demo_already_loaded",
            "message": "Demo data already loaded. Use Reset Demo to regenerate a clean scenario.",
        }

    events = generate_full_demo_dataset()
    db.add_all(events)
    db.commit()
    for e in events:
        db.refresh(e)

    alerts = detect_alerts_for_events(db, events)
    incidents = correlate_alerts_into_incidents(db, alerts)

    for inc in incidents:
        await enrich_incident(db, inc)
        create_pending_response_action(db, inc)

    record_audit_event(db, event="DEMO_DATA_LOADED", action="LOAD_DEMO", user=user,
                        metadata={"event_count": len(events), "incidents_created": len(incidents)})

    return {
        "status": "loaded",
        "events_created": len(events),
        "alerts_created": len(alerts),
        "incidents_created": len(incidents),
        "incident_ids": [i.id for i in incidents],
    }


@router.post("/reset")
def reset_demo(db: Session = Depends(get_db), user: User = Depends(require_analyst_or_admin)):
    demo_event_ids = [e.id for e in db.query(SecurityEvent.id).filter(SecurityEvent.is_demo_data == True).all()]  # noqa: E712
    demo_alert_ids = [a.id for a in db.query(Alert.id).filter(Alert.is_demo_data == True).all()]  # noqa: E712
    demo_incident_ids = [i.id for i in db.query(Incident.id).filter(Incident.is_demo_data == True).all()]  # noqa: E712

    db.query(ResponseAction).filter(ResponseAction.incident_id.in_(demo_incident_ids)).delete(synchronize_session=False)
    db.query(IncidentEvidence).filter(IncidentEvidence.incident_id.in_(demo_incident_ids)).delete(synchronize_session=False)
    db.query(Alert).filter(Alert.id.in_(demo_alert_ids)).delete(synchronize_session=False)
    db.query(Incident).filter(Incident.id.in_(demo_incident_ids)).delete(synchronize_session=False)
    db.query(SecurityEvent).filter(SecurityEvent.id.in_(demo_event_ids)).delete(synchronize_session=False)
    db.commit()

    record_audit_event(db, event="DEMO_DATA_RESET", action="RESET_DEMO", user=user, metadata={})
    return {"status": "reset_complete"}
