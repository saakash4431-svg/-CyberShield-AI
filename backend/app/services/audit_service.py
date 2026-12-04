import hashlib
import json
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.models import AuditLog, User

GENESIS_HASH = "0" * 64


def _compute_hash(previous_hash: str, timestamp: str, username: str, event: str,
                   action: str, metadata_json: str) -> str:
    payload = f"{previous_hash}|{timestamp}|{username}|{event}|{action}|{metadata_json}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def record_audit_event(
    db: Session,
    event: str,
    action: Optional[str] = None,
    user: Optional[User] = None,
    metadata: Optional[dict] = None,
) -> AuditLog:
    last = db.query(AuditLog).order_by(AuditLog.seq.desc()).first()
    previous_hash = last.current_hash if last else GENESIS_HASH
    next_seq = (last.seq + 1) if last else 1

    timestamp = datetime.now(timezone.utc)
    ts_str = timestamp.isoformat()
    username = user.username if user else "system"
    metadata_json = json.dumps(metadata or {}, sort_keys=True, default=str)

    current_hash = _compute_hash(previous_hash, ts_str, username, event, action or "", metadata_json)

    log = AuditLog(
        seq=next_seq,
        timestamp=timestamp,
        user_id=user.id if user else None,
        username=username,
        event=event,
        action=action,
        metadata_json=metadata_json,
        previous_hash=previous_hash,
        current_hash=current_hash,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def verify_audit_chain(db: Session) -> dict:
    logs = db.query(AuditLog).order_by(AuditLog.seq.asc()).all()
    previous_hash = GENESIS_HASH
    broken_at = None

    for log in logs:
        ts_str = log.timestamp.replace(tzinfo=timezone.utc).isoformat() if log.timestamp.tzinfo is None else log.timestamp.isoformat()
        expected_hash = _compute_hash(
            previous_hash, ts_str, log.username or "system", log.event,
            log.action or "", log.metadata_json or "{}"
        )
        if log.previous_hash != previous_hash or log.current_hash != expected_hash:
            broken_at = log.id
            break
        previous_hash = log.current_hash

    verified = broken_at is None
    return {
        "verified": verified,
        "total_records": len(logs),
        "broken_at_record": broken_at,
        "message": "Audit integrity verified." if verified else "Audit integrity verification failed.",
        "note": "This is a tamper-evident hash-chained audit trail, not a claim of absolute immutability.",
    }


def reset_audit_chain(db: Session):
    db.query(AuditLog).delete()
    db.commit()
