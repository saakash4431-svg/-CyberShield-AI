from collections import Counter
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import SecurityEvent, Incident, IncidentStatusEnum, IncidentDecisionEnum, User
from app.schemas.schemas import AnalyticsOut
from app.security.auth import get_current_user

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("", response_model=AnalyticsOut)
def analytics(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    total_events = db.query(SecurityEvent).count()
    incidents = db.query(Incident).all()

    active_incidents = sum(1 for i in incidents if i.status in (IncidentStatusEnum.OPEN, IncidentStatusEnum.INVESTIGATING))
    critical_incidents = sum(1 for i in incidents if i.severity.value == "CRITICAL")
    high_risk_incidents = sum(1 for i in incidents if i.severity.value in ("HIGH", "CRITICAL"))
    resolved_incidents = sum(1 for i in incidents if i.status == IncidentStatusEnum.RESOLVED)

    decided = [i for i in incidents if i.decision != IncidentDecisionEnum.UNDETERMINED]
    false_positives = sum(1 for i in decided if i.decision == IncidentDecisionEnum.FALSE_POSITIVE)
    false_positive_rate = round((false_positives / len(decided)) * 100, 1) if decided else 0.0

    severity_distribution = dict(Counter(i.severity.value for i in incidents))
    attack_categories = dict(Counter(i.attack_category or "Unknown" for i in incidents))

    now = datetime.now(timezone.utc)
    trend = []
    for days_ago in range(6, -1, -1):
        day_start = (now - timedelta(days=days_ago)).replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)
        day_naive_start = day_start.replace(tzinfo=None)
        day_naive_end = day_end.replace(tzinfo=None)
        count = db.query(SecurityEvent).filter(
            SecurityEvent.timestamp >= day_naive_start,
            SecurityEvent.timestamp < day_naive_end,
        ).count()
        trend.append({"date": day_start.strftime("%Y-%m-%d"), "events": count})

    return AnalyticsOut(
        total_events=total_events,
        active_incidents=active_incidents,
        critical_incidents=critical_incidents,
        high_risk_incidents=high_risk_incidents,
        resolved_incidents=resolved_incidents,
        false_positive_rate=false_positive_rate,
        severity_distribution=severity_distribution,
        attack_categories=attack_categories,
        threat_trend=trend,
    )
