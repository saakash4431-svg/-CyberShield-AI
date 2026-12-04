import csv
import io
import json
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Body
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import SecurityEvent, SeverityEnum, User
from app.schemas.schemas import SecurityEventOut
from app.security.auth import get_current_user, require_analyst_or_admin
from app.services.audit_service import record_audit_event
from app.detection.engine import (
    detect_alerts_for_events,
    correlate_alerts_into_incidents,
)
from app.services.incident_service import (
    enrich_incident,
    create_pending_response_action,
)

router = APIRouter(prefix="/api/events", tags=["events"])


ALLOWED_EVENT_TYPES = {
    "FAILED_LOGIN",
    "SUCCESSFUL_LOGIN",
    "SUSPICIOUS_FILE_ACCESS",
    "SUSPICIOUS_NETWORK_ACTIVITY",
    "PORT_SCAN",
}

MAX_UPLOAD_ROWS = 2000


# ============================================================
# LIST EVENTS
# ============================================================

@router.get(
    "",
    response_model=List[SecurityEventOut]
)
def list_events(
    limit: int = 200,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    events = (
        db.query(SecurityEvent)
        .order_by(SecurityEvent.timestamp.desc())
        .limit(min(limit, 1000))
        .all()
    )

    return events


# ============================================================
# REAL-TIME EVENT INGESTION
# ============================================================

@router.post("/ingest")
async def ingest_event(
    event: dict = Body(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    event_type = str(
        event.get("event_type", "")
    ).upper().strip()

    if event_type not in ALLOWED_EVENT_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Unsupported event_type."
        )

    ts_raw = event.get("timestamp")

    try:
        ts = (
            datetime.fromisoformat(ts_raw)
            if ts_raw
            else datetime.now(timezone.utc)
        )
    except Exception:
        ts = datetime.now(timezone.utc)

    severity_raw = str(
        event.get("severity", "MEDIUM")
    ).upper()

    severity = (
        severity_raw
        if severity_raw in SeverityEnum.__members__
        else "MEDIUM"
    )

    security_event = SecurityEvent(
        timestamp=ts,
        event_type=event_type,
        source_ip=str(
            event.get("source_ip") or ""
        )[:64] or None,
        target=str(
            event.get("target") or ""
        )[:128] or None,
        username_involved=str(
            event.get("username_involved") or ""
        )[:128] or None,
        severity=SeverityEnum(severity),
        details=str(
            event.get("details") or ""
        )[:1000] or None,
        is_demo_data=False,
    )

    incidents = await _process_and_pipeline(
        db,
        [security_event],
        user
    )

    return {
        "message": "Event ingested successfully",
        "event_id": security_event.id,
        "incidents_created": len(incidents),
        "incident_ids": [
            incident.id
            for incident in incidents
        ],
    }


# ============================================================
# COMMON EVENT PROCESSING PIPELINE
# ============================================================

async def _process_and_pipeline(
    db: Session,
    events: List[SecurityEvent],
    user: User
):
    """
    Run new events through:

    Event
      ↓
    Detection
      ↓
    Alert
      ↓
    Correlation
      ↓
    Incident
      ↓
    Attack Story
      ↓
    Risk / AI Analysis
      ↓
    Response Recommendation
    """

    # --------------------------------------------------------
    # 1. Store events
    # --------------------------------------------------------

    db.add_all(events)
    db.commit()

    for event in events:
        db.refresh(event)


    # --------------------------------------------------------
    # 2. Detect alerts
    # --------------------------------------------------------

    alerts = detect_alerts_for_events(
        db,
        events
    )


    # --------------------------------------------------------
    # 3. Correlate alerts into incidents
    # --------------------------------------------------------

    incidents = correlate_alerts_into_incidents(
        db,
        alerts
    )


    # --------------------------------------------------------
    # 4. Enrich every incident
    # --------------------------------------------------------

    for incident in incidents:

        # Creates:
        # - Attack Story
        # - Evidence
        # - Risk analysis
        # - AI analysis
        # - Recommendation

        await enrich_incident(
            db,
            incident
        )


        # ----------------------------------------------------
        # 5. Create pending response action
        # ----------------------------------------------------

        create_pending_response_action(
            db,
            incident
        )


    # --------------------------------------------------------
    # 6. Audit trail
    # --------------------------------------------------------

    record_audit_event(
        db,
        event="EVENTS_INGESTED",
        action="INGEST",
        user=user,
        metadata={
            "event_count": len(events),
            "incidents_created": len(incidents),
        }
    )


    return incidents


# ============================================================
# LOG FILE UPLOAD
# ============================================================

@router.post("/upload")
async def upload_log_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(require_analyst_or_admin)
):

    filename = (
        file.filename or ""
    ).lower()


    # --------------------------------------------------------
    # Validate file type
    # --------------------------------------------------------

    if not (
        filename.endswith(".csv")
        or filename.endswith(".json")
    ):
        raise HTTPException(
            status_code=400,
            detail="Only .csv or .json files are supported."
        )


    # --------------------------------------------------------
    # Read file
    # --------------------------------------------------------

    raw = await file.read()


    if len(raw) > 5 * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail="File too large (max 5MB)."
        )


    # --------------------------------------------------------
    # Decode
    # --------------------------------------------------------

    try:
        text = raw.decode("utf-8")

    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="File must be UTF-8 encoded text."
        )


    # --------------------------------------------------------
    # Parse CSV / JSON
    # --------------------------------------------------------

    rows = []

    try:

        if filename.endswith(".csv"):

            reader = csv.DictReader(
                io.StringIO(text)
            )

            rows = list(reader)

        else:

            parsed = json.loads(text)

            rows = (
                parsed
                if isinstance(parsed, list)
                else parsed.get("events", [])
            )

    except Exception:

        raise HTTPException(
            status_code=400,
            detail=(
                "Could not parse file. "
                "Ensure valid CSV/JSON structure."
            )
        )


    # --------------------------------------------------------
    # Validate row count
    # --------------------------------------------------------

    if len(rows) > MAX_UPLOAD_ROWS:

        raise HTTPException(
            status_code=400,
            detail=(
                f"Too many rows "
                f"(max {MAX_UPLOAD_ROWS})."
            )
        )


    # --------------------------------------------------------
    # Convert rows into SecurityEvent objects
    # --------------------------------------------------------

    events = []

    for row in rows:

        event_type = str(
            row.get("event_type", "")
        ).upper().strip()


        if event_type not in ALLOWED_EVENT_TYPES:
            continue


        # Timestamp
        ts_raw = row.get("timestamp")

        try:

            ts = (
                datetime.fromisoformat(ts_raw)
                if ts_raw
                else datetime.now(timezone.utc)
            )

        except Exception:

            ts = datetime.now(timezone.utc)


        # Severity
        severity_raw = str(
            row.get("severity", "MEDIUM")
        ).upper()

        severity = (
            severity_raw
            if severity_raw in SeverityEnum.__members__
            else "MEDIUM"
        )


        events.append(
            SecurityEvent(

                timestamp=ts,

                event_type=event_type,

                source_ip=str(
                    row.get("source_ip") or ""
                )[:64] or None,

                target=str(
                    row.get("target") or ""
                )[:128] or None,

                username_involved=str(
                    row.get("username_involved") or ""
                )[:128] or None,

                severity=SeverityEnum(
                    severity
                ),

                details=str(
                    row.get("details") or ""
                )[:1000] or None,

                is_demo_data=False,
            )
        )


    # --------------------------------------------------------
    # No valid events
    # --------------------------------------------------------

    if not events:

        raise HTTPException(
            status_code=400,
            detail=(
                "No valid recognized "
                "events found in file."
            )
        )


    # --------------------------------------------------------
    # Run complete pipeline
    # --------------------------------------------------------

    incidents = await _process_and_pipeline(
        db,
        events,
        user
    )


    return {

        "ingested_events": len(events),

        "incidents_created": len(incidents),

        "incident_ids": [
            incident.id
            for incident in incidents
        ],
    }