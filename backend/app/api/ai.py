from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import Incident, User
from app.security.auth import get_current_user
from app.services.incident_service import enrich_incident
from app.ai.ai_service import ai_is_configured

router = APIRouter(prefix="/api/ai", tags=["ai"])


@router.get("/status")
def ai_status(user: User = Depends(get_current_user)):
    return {
        "ai_configured": ai_is_configured(),
        "mode": "AI-Assisted Analysis (Claude) available" if ai_is_configured() else "Rule-Based Analysis only",
    }


@router.post("/analyze/{incident_id}")
async def analyze_incident(incident_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    incident = await enrich_incident(db, incident)
    return {"status": "analyzed", "ai_source": incident.ai_source}
