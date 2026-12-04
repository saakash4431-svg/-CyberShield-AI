import json

from sqlalchemy.orm import Session

from app.models.models import Incident, SecurityEvent, IncidentEvidence, Alert, ResponseAction
from app.ai import ai_service


def get_incident_events(db: Session, incident: Incident) -> list:
    event_ids = [
        a.event_id for a in db.query(Alert).filter(Alert.incident_id == incident.id).all()
    ]
    events = (
        db.query(SecurityEvent)
        .filter(SecurityEvent.id.in_(event_ids))
        .order_by(SecurityEvent.timestamp.asc())
        .all()
    )
    return events


async def enrich_incident(db: Session, incident: Incident) -> Incident:
    """Populate attack story, AI analysis, and recommendation for an incident."""
    events = get_incident_events(db, incident)
    if not events:
        return incident

    # Attack story (deterministic, always available)
    story = ai_service.build_attack_story(events)
    incident.attack_story_json = json.dumps(story)

    # Persist per-stage evidence records
    db.query(IncidentEvidence).filter(IncidentEvidence.incident_id == incident.id).delete()
    for step in story:
        for ev in step["evidence"]:
            db.add(IncidentEvidence(
                incident_id=incident.id,
                story_step_index=step["stage_number"],
                event_id=ev["event_id"],
                evidence_type=step["evidence_type"],
                description=f"{ev['event_type']} at {ev['timestamp']}"
                            + (f" from {ev['source_ip']}" if ev['source_ip'] else ""),
            ))

    risk_factors = json.loads(incident.risk_factors_json or "[]")

    # Analysis: rule-based always computed; Claude enrichment attempted if configured
    rb_analysis = ai_service.rule_based_analysis(incident, events, risk_factors)
    analysis = rb_analysis
    ai_enriched = await ai_service.claude_enrich_analysis(incident, events, rb_analysis)
    if ai_enriched:
        # Keep confirmed evidence grounded in rule-based facts; let AI enrich
        # the narrative conclusion/inference/confidence only.
        analysis = {
            "conclusion": ai_enriched.get("conclusion", rb_analysis["conclusion"]),
            "confirmed_evidence": rb_analysis["confirmed_evidence"],
            "inference": ai_enriched.get("inference", rb_analysis["inference"]),
            "confidence": ai_enriched.get("confidence", rb_analysis["confidence"]),
            "source": ai_service.AI_ASSISTED_LABEL,
            "disclaimer": ai_enriched.get("disclaimer", rb_analysis["disclaimer"]),
        }

    incident.ai_analysis_json = json.dumps(analysis)
    incident.ai_source = analysis["source"]

    # Recommendation (rule-based; kept deterministic/safe regardless of AI availability)
    recommendation = ai_service.rule_based_recommendation(incident)
    incident.recommendation_json = json.dumps(recommendation)

    db.commit()
    db.refresh(incident)
    return incident


def create_pending_response_action(db: Session, incident: Incident) -> ResponseAction:
    rec = json.loads(incident.recommendation_json or "{}")
    existing = db.query(ResponseAction).filter(
        ResponseAction.incident_id == incident.id,
        ResponseAction.decision == "PENDING",
    ).first()
    if existing:
        return existing
    action = ResponseAction(
        incident_id=incident.id,
        action_type=rec.get("action_type", "ISOLATE_DEVICE"),
        reason=rec.get("reason", ""),
        potential_impact=rec.get("potential_impact", ""),
        requires_approval=rec.get("requires_approval", True),
    )
    db.add(action)
    db.commit()
    db.refresh(action)
    return action
