from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.models import ResponseAction, ResponseDecisionEnum

SIMULATED_ACTION_LABELS = {
    "BLOCK_IP": "Simulated IP Block",
    "ISOLATE_DEVICE": "Simulated Device Isolation",
    "DISABLE_ACCOUNT": "Simulated Account Restriction",
}


def execute_simulated_response(db: Session, response: ResponseAction) -> ResponseAction:
    """
    DEMO / SIMULATED RESPONSE ONLY.
    This never modifies real network infrastructure, firewalls, identity
    providers, or endpoints. It only records a simulated outcome.
    """
    response.executed = True
    response.executed_at = datetime.now(timezone.utc)
    response.execution_status = "SUCCESS"
    response.is_simulated = True
    db.commit()
    db.refresh(response)
    return response


def action_label(action_type: str) -> str:
    return SIMULATED_ACTION_LABELS.get(action_type, "Simulated Response Action")
