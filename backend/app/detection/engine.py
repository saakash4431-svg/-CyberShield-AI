"""
Deterministic rule-based detection and correlation engine.
This is the always-available fallback path (works with no external AI).
"""

import json
from collections import defaultdict
from datetime import timedelta

from sqlalchemy.orm import Session

from app.models.models import (
    SecurityEvent,
    Alert,
    Incident,
    SeverityEnum,
    IncidentStatusEnum,
)


SUSPICIOUS_EVENT_TYPES = {
    "FAILED_LOGIN",
    "PORT_SCAN",
    "SUSPICIOUS_FILE_ACCESS",
    "SUSPICIOUS_NETWORK_ACTIVITY",
}

NOTABLE_TYPES = SUSPICIOUS_EVENT_TYPES | {
    "SUCCESSFUL_LOGIN"
}

CORRELATION_WINDOW_MINUTES = 10


# ============================================================
# ALERT DETECTION
# ============================================================

def detect_alerts_for_events(db: Session, events: list) -> list:
    """Create Alert records for events that individually warrant attention."""

    alerts = []

    for ev in events:

        if ev.event_type == "FAILED_LOGIN":

            alert = Alert(
                event_id=ev.id,
                alert_type="AUTH_ANOMALY",
                severity=SeverityEnum.MEDIUM,
                description=(
                    f"Failed login attempt from "
                    f"{ev.source_ip or 'unknown source'}"
                ),
                is_demo_data=ev.is_demo_data,
            )

        elif ev.event_type == "PORT_SCAN":

            alert = Alert(
                event_id=ev.id,
                alert_type="RECON_ACTIVITY",
                severity=SeverityEnum.MEDIUM,
                description=(
                    f"Possible reconnaissance activity from "
                    f"{ev.source_ip or 'unknown source'}"
                ),
                is_demo_data=ev.is_demo_data,
            )

        elif ev.event_type == "SUSPICIOUS_FILE_ACCESS":

            alert = Alert(
                event_id=ev.id,
                alert_type="DATA_ACCESS_ANOMALY",
                severity=SeverityEnum.HIGH,
                description=(
                    f"Unusual file access on "
                    f"{ev.target or 'unknown target'}"
                ),
                is_demo_data=ev.is_demo_data,
            )

        elif ev.event_type == "SUSPICIOUS_NETWORK_ACTIVITY":

            alert = Alert(
                event_id=ev.id,
                alert_type="NETWORK_ANOMALY",
                severity=SeverityEnum.HIGH,
                description=(
                    f"Unusual network activity involving "
                    f"{ev.target or 'unknown target'}"
                ),
                is_demo_data=ev.is_demo_data,
            )

        elif (
            ev.event_type == "SUCCESSFUL_LOGIN"
            and ev.source_ip
            and ev.source_ip.startswith(
                ("203.", "198.51.", "192.0.2.")
            )
        ):

            alert = Alert(
                event_id=ev.id,
                alert_type="LOGIN_ANOMALY",
                severity=SeverityEnum.MEDIUM,
                description=(
                    f"Successful login from unusual source "
                    f"{ev.source_ip}"
                ),
                is_demo_data=ev.is_demo_data,
            )

        else:
            continue

        db.add(alert)
        alerts.append(alert)

    db.commit()

    for alert in alerts:
        db.refresh(alert)

    return alerts


# ============================================================
# ALERT CORRELATION
# ============================================================

def correlate_alerts_into_incidents(
    db: Session,
    alerts: list
) -> list:
    """
    Correlate newly generated alerts with recent alerts already
    stored in the database.

    This allows repeated events such as:

        FAILED_LOGIN
        FAILED_LOGIN
        FAILED_LOGIN
        FAILED_LOGIN
        FAILED_LOGIN

    to become one correlated incident.
    """

    if not alerts:
        return []

    groups = defaultdict(list)

    # --------------------------------------------------------
    # First identify the grouping keys from NEW alerts
    # --------------------------------------------------------

    for alert in alerts:

        event = (
            db.query(SecurityEvent)
            .filter(SecurityEvent.id == alert.event_id)
            .first()
        )

        if not event:
            continue

        key = (
            event.source_ip
            or event.username_involved
            or event.target
            or "unknown"
        )

        groups[key].append((alert, event))


    incidents = []


    # --------------------------------------------------------
    # For every source/target group, look at recent DB events
    # --------------------------------------------------------

    for key, new_pairs in groups.items():

        new_pairs.sort(
            key=lambda pair: pair[1].timestamp
        )

        newest_event = new_pairs[-1][1]

        window_start = (
            newest_event.timestamp
            - timedelta(
                minutes=CORRELATION_WINDOW_MINUTES
            )
        )

        window_end = (
            newest_event.timestamp
            + timedelta(
                minutes=CORRELATION_WINDOW_MINUTES
            )
        )


        # ----------------------------------------------------
        # Get all recent events sharing the same source
        # ----------------------------------------------------

        recent_events_query = (
            db.query(SecurityEvent)
            .filter(
                SecurityEvent.timestamp >= window_start,
                SecurityEvent.timestamp <= window_end,
                SecurityEvent.source_ip == key,
            )
            .order_by(SecurityEvent.timestamp.asc())
            .all()
        )


        # ----------------------------------------------------
        # Get alerts belonging to those events
        # ----------------------------------------------------

        all_pairs = []

        for event in recent_events_query:

            event_alerts = (
                db.query(Alert)
                .filter(Alert.event_id == event.id)
                .all()
            )

            for alert in event_alerts:

                all_pairs.append(
                    (alert, event)
                )


        # ----------------------------------------------------
        # If source_ip was unavailable, use the new pairs
        # ----------------------------------------------------

        if not all_pairs:

            all_pairs = new_pairs


        # Remove duplicates
        unique_pairs = {}

        for alert, event in all_pairs:

            unique_pairs[alert.id] = (
                alert,
                event
            )

        all_pairs = list(
            unique_pairs.values()
        )


        all_pairs.sort(
            key=lambda pair: pair[1].timestamp
        )


        # ----------------------------------------------------
        # Split into 10-minute clusters
        # ----------------------------------------------------

        clusters = []
        current = []

        for alert, event in all_pairs:

            if not current:

                current = [
                    (alert, event)
                ]

                continue


            last_ts = current[-1][1].timestamp

            if (
                event.timestamp - last_ts
            ) <= timedelta(
                minutes=CORRELATION_WINDOW_MINUTES
            ):

                current.append(
                    (alert, event)
                )

            else:

                clusters.append(
                    current
                )

                current = [
                    (alert, event)
                ]


        if current:

            clusters.append(
                current
            )


        # ----------------------------------------------------
        # Build/update incidents
        # ----------------------------------------------------

        for cluster in clusters:

            incident = _build_incident_from_cluster(
                db,
                key,
                cluster
            )

            if incident:

                incidents.append(
                    incident
                )


    # Remove duplicate incident IDs
    unique_incidents = {}

    for incident in incidents:

        unique_incidents[incident.id] = incident

    return list(
        unique_incidents.values()
    )


# ============================================================
# BUILD OR UPDATE INCIDENT
# ============================================================

def _build_incident_from_cluster(
    db: Session,
    key: str,
    cluster: list
) -> Incident:

    alerts_events = cluster

    events = [
        event
        for _, event in alerts_events
    ]

    event_types = [
        event.event_type
        for event in events
    ]


    # --------------------------------------------------------
    # Ignore empty cluster
    # --------------------------------------------------------

    if len(alerts_events) < 1:
        return None


    only_low_normal = (
        all(
            event.severity == SeverityEnum.LOW
            for event in events
        )
        and len(events) < 2
    )

    if only_low_normal:
        return None


    # --------------------------------------------------------
    # Analyze event pattern
    # --------------------------------------------------------

    failed_logins = sum(
        1
        for event_type in event_types
        if event_type == "FAILED_LOGIN"
    )


    has_success_after_fail = (
        "SUCCESSFUL_LOGIN" in event_types
        and failed_logins > 0
    )


    has_file_access = (
        "SUSPICIOUS_FILE_ACCESS"
        in event_types
    )


    has_network = (
        "SUSPICIOUS_NETWORK_ACTIVITY"
        in event_types
    )


    has_port_scan = (
        "PORT_SCAN"
        in event_types
    )


    suspicious_source = any(
        event.source_ip
        and event.source_ip.startswith(
            (
                "203.",
                "198.51.",
                "192.0.2.",
            )
        )
        for event in events
    )


    # --------------------------------------------------------
    # Determine attack category
    # --------------------------------------------------------

    if has_port_scan and not failed_logins:

        category = (
            "Reconnaissance Activity"
        )

    elif (
        failed_logins
        and has_success_after_fail
        and (
            has_file_access
            or has_network
        )
    ):

        category = (
            "Multi-Stage Credential Attack"
        )

    elif (
        failed_logins
        and has_success_after_fail
    ):

        category = (
            "Credential-Based Intrusion"
        )

    elif failed_logins:

        category = (
            "Brute-Force Authentication Activity"
        )

    elif has_file_access:

        category = (
            "Suspicious Data Access"
        )

    else:

        category = (
            "Suspicious Activity"
        )


    # --------------------------------------------------------
    # Calculate risk
    # --------------------------------------------------------

    risk_score, risk_factors = compute_risk_score(
        failed_logins=failed_logins,
        has_success_after_fail=has_success_after_fail,
        suspicious_source=suspicious_source,
        has_file_access=has_file_access,
        has_network=has_network,
        has_port_scan=has_port_scan,
        correlated_event_count=len(events),
    )


    severity = severity_from_score(
        risk_score
    )


    # --------------------------------------------------------
    # Correlation reason
    # --------------------------------------------------------

    correlation_reason_parts = []


    if failed_logins:

        correlation_reason_parts.append(
            f"{failed_logins} failed login(s)"
        )


    if suspicious_source:

        correlation_reason_parts.append(
            "unusual/suspicious source IP"
        )


    if has_success_after_fail:

        correlation_reason_parts.append(
            "successful login following failures"
        )


    if has_file_access:

        correlation_reason_parts.append(
            "suspicious file access"
        )


    if has_network:

        correlation_reason_parts.append(
            "suspicious network activity"
        )


    if has_port_scan:

        correlation_reason_parts.append(
            "port scanning indicators"
        )


    correlation_reason = (
        f"{len(events)} related events "
        f"sharing source/target '{key}' "
        f"within a "
        f"{CORRELATION_WINDOW_MINUTES}-minute window: "
        + ", ".join(
            correlation_reason_parts
        )
    )


    # ========================================================
    # CHECK FOR EXISTING OPEN INCIDENT
    # ========================================================

    existing_incident = (
        db.query(Incident)
        .filter(
            Incident.status == IncidentStatusEnum.OPEN,
            Incident.source_ip == key,
        )
        .order_by(
            Incident.time_window_end.desc()
        )
        .first()
    )


    # ========================================================
    # UPDATE EXISTING INCIDENT
    # ========================================================

    if existing_incident:

        existing_incident.title = (
            f"{category} involving {key}"
        )

        existing_incident.attack_category = (
            category
        )

        existing_incident.severity = (
            severity
        )

        existing_incident.risk_score = (
            risk_score
        )

        existing_incident.risk_factors_json = (
            json.dumps(risk_factors)
        )

        existing_incident.correlation_reason = (
            correlation_reason
        )

        existing_incident.source_ip = (
            events[0].source_ip
        )

        existing_incident.target = (
            events[-1].target
        )

        existing_incident.time_window_start = (
            events[0].timestamp
        )

        existing_incident.time_window_end = (
            events[-1].timestamp
        )


        db.commit()
        db.refresh(existing_incident)


        # Attach all alerts to this incident
        for alert, _ in alerts_events:

            alert.incident_id = (
                existing_incident.id
            )

        db.commit()


        return existing_incident


    # ========================================================
    # CREATE NEW INCIDENT
    # ========================================================

    incident = Incident(

        title=(
            f"{category} involving {key}"
        ),

        attack_category=category,

        severity=severity,

        risk_score=risk_score,

        risk_factors_json=json.dumps(
            risk_factors
        ),

        status=IncidentStatusEnum.OPEN,

        correlation_reason=(
            correlation_reason
        ),

        source_ip=events[0].source_ip,

        target=events[-1].target,

        time_window_start=(
            events[0].timestamp
        ),

        time_window_end=(
            events[-1].timestamp
        ),

        is_demo_data=any(
            event.is_demo_data
            for event in events
        ),
    )


    db.add(incident)
    db.commit()
    db.refresh(incident)


    # Attach alerts to incident
    for alert, _ in alerts_events:

        alert.incident_id = (
            incident.id
        )

    db.commit()


    return incident


# ============================================================
# RISK SCORE
# ============================================================

def compute_risk_score(
    failed_logins,
    has_success_after_fail,
    suspicious_source,
    has_file_access,
    has_network,
    has_port_scan,
    correlated_event_count,
):

    factors = []
    score = 0


    # Repeated authentication failures
    if failed_logins >= 2:

        pts = min(
            25,
            8 + failed_logins * 3
        )

        score += pts

        factors.append({
            "label": (
                f"{failed_logins} repeated "
                f"authentication failures"
            ),
            "points": pts,
        })


    # Suspicious source
    if suspicious_source:

        score += 20

        factors.append({
            "label": (
                "Suspicious / unusual source IP"
            ),
            "points": 20,
        })


    # Successful login after failures
    if has_success_after_fail:

        score += 20

        factors.append({
            "label": (
                "Successful login after failures"
            ),
            "points": 20,
        })


    # File access
    if has_file_access:

        score += 15

        factors.append({
            "label": (
                "Suspicious file activity"
            ),
            "points": 15,
        })


    # Network activity
    if has_network:

        score += 11

        factors.append({
            "label": (
                "Correlated suspicious "
                "network activity"
            ),
            "points": 11,
        })


    # Port scan
    if has_port_scan:

        score += 12

        factors.append({
            "label": (
                "Reconnaissance / "
                "port-scan indicators"
            ),
            "points": 12,
        })


    # High number of correlated events
    if correlated_event_count >= 5:

        score += 8

        factors.append({
            "label": (
                "High number of "
                "correlated indicators"
            ),
            "points": 8,
        })


    score = min(
        100,
        score
    )


    return score, factors


# ============================================================
# SEVERITY
# ============================================================

def severity_from_score(
    score: int
) -> SeverityEnum:

    if score >= 80:
        return SeverityEnum.CRITICAL

    if score >= 60:
        return SeverityEnum.HIGH

    if score >= 30:
        return SeverityEnum.MEDIUM

    return SeverityEnum.LOW