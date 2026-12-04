"""
AI Service Abstraction
======================

    AI Service
       |-- LLM Provider (Anthropic Claude, optional)
       `-- Deterministic Rule-Based Fallback (always available)

The application MUST function fully with no external AI API. If
ANTHROPIC_API_KEY is not configured, every call in this module
transparently uses the rule-based fallback and labels its output
"Rule-Based Analysis". If a key is configured, the system additionally
attempts an "AI-Assisted Analysis" pass and falls back safely on any
error (timeout, malformed response, network failure).
"""
import json
from datetime import datetime
from typing import Optional

import httpx
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.models import SecurityEvent, Incident

settings = get_settings()

RULE_BASED_LABEL = "Rule-Based Analysis"
AI_ASSISTED_LABEL = "AI-Assisted Analysis"


def ai_is_configured() -> bool:
    return bool(settings.ANTHROPIC_API_KEY)


# ---------------------------------------------------------------------------
# Attack Story Reconstruction (rule-based, deterministic, always available)
# ---------------------------------------------------------------------------

STAGE_LABELS = {
    "FAILED_LOGIN": ("Initial Authentication Anomaly", "Multiple failed login attempts detected."),
    "SUCCESSFUL_LOGIN": ("Possible Account Access", "A successful login was observed."),
    "SUSPICIOUS_FILE_ACCESS": ("Suspicious File Activity", "Unusual file access occurred."),
    "SUSPICIOUS_NETWORK_ACTIVITY": ("Suspicious Network Activity", "Additional unusual network activity was detected."),
    "PORT_SCAN": ("Reconnaissance Activity", "Port scanning behavior was detected against internal hosts."),
}


def build_attack_story(events: list) -> list:
    """
    Deterministically group the incident's events into narrative stages and
    attach confirmed evidence for each stage. Returns a list of steps:
    {stage_number, title, summary, evidence: [...], evidence_type}
    """
    story = []
    seen_types = []
    for ev in events:
        if ev.event_type not in seen_types:
            seen_types.append(ev.event_type)

    for idx, ev_type in enumerate(seen_types, start=1):
        title, summary = STAGE_LABELS.get(ev_type, (ev_type.replace("_", " ").title(), "Related activity detected."))
        stage_events = [e for e in events if e.event_type == ev_type]
        evidence = [
            {
                "event_id": e.id,
                "timestamp": e.timestamp.isoformat(),
                "source_ip": e.source_ip,
                "target": e.target,
                "event_type": e.event_type,
                "details": e.details,
            }
            for e in stage_events
        ]
        story.append({
            "stage_number": idx,
            "title": title,
            "summary": summary,
            "evidence_type": "CONFIRMED",
            "evidence": evidence,
        })

    if story:
        last_ev_type = seen_types[-1]
        story.append({
            "stage_number": len(story) + 1,
            "title": "Current Assessment",
            "summary": _assessment_summary(seen_types),
            "evidence_type": "AI_INFERENCE",
            "evidence": [],
        })
    return story


def _assessment_summary(seen_types: list) -> str:
    if "SUSPICIOUS_FILE_ACCESS" in seen_types and "SUCCESSFUL_LOGIN" in seen_types and "FAILED_LOGIN" in seen_types:
        return "Possible credential-based intrusion requiring investigation."
    if "PORT_SCAN" in seen_types and len(seen_types) <= 2:
        return "Possible reconnaissance activity requiring monitoring."
    if "FAILED_LOGIN" in seen_types and "SUCCESSFUL_LOGIN" not in seen_types:
        return "Possible brute-force attempt; no confirmed successful access yet."
    return "Suspicious activity pattern requiring analyst review."


# ---------------------------------------------------------------------------
# AI Analysis (conclusion / evidence / inference / confidence)
# ---------------------------------------------------------------------------

def rule_based_analysis(incident: Incident, events: list, risk_factors: list) -> dict:
    confirmed = []
    for e in events:
        confirmed.append(f"{e.event_type.replace('_', ' ').title()} at {e.timestamp.strftime('%H:%M:%S')}"
                          + (f" from {e.source_ip}" if e.source_ip else ""))

    inference = _assessment_summary([e.event_type for e in events])
    confidence = min(97, 55 + int(incident.risk_score * 0.4))

    return {
        "conclusion": incident.attack_category or "Suspicious activity detected",
        "confirmed_evidence": confirmed,
        "inference": inference,
        "confidence": confidence,
        "source": RULE_BASED_LABEL,
        "disclaimer": "Confidence is a system estimate based on rule weightings, not proof of malicious activity.",
    }


def rule_based_recommendation(incident: Incident) -> dict:
    category = (incident.attack_category or "").lower()
    if "credential" in category or "brute" in category:
        action = "BLOCK_IP"
        action_label = f"Temporarily block suspicious source IP {incident.source_ip or ''}".strip()
        reason = "Repeated authentication failures combined with elevated risk indicators suggest a credential attack in progress."
        impact = "Blocking this IP may interrupt legitimate traffic if the source is shared (e.g. NAT/VPN gateway)."
    elif "data access" in category or "file" in category:
        action = "DISABLE_ACCOUNT"
        action_label = "Temporarily restrict the involved user account pending investigation."
        reason = "Unusual file access following authentication suggests possible unauthorized data access."
        impact = "The affected user will lose access to systems until the account is reviewed and re-enabled."
    elif "reconnaissance" in category:
        action = "BLOCK_IP"
        action_label = f"Temporarily block scanning source IP {incident.source_ip or ''}".strip()
        reason = "Port-scanning patterns indicate reconnaissance that often precedes an intrusion attempt."
        impact = "Minimal impact expected; blocked traffic is limited to the scanning source."
    else:
        action = "ISOLATE_DEVICE"
        action_label = f"Isolate the affected host ({incident.target or 'unknown target'}) from the network."
        reason = "Correlated suspicious indicators warrant containment while the incident is investigated."
        impact = "Isolating the device will interrupt any legitimate work being performed on it."

    return {
        "action_type": action,
        "action_label": action_label,
        "reason": reason,
        "potential_impact": impact,
        "requires_approval": True,
        "source": RULE_BASED_LABEL,
    }


# ---------------------------------------------------------------------------
# Optional Claude-backed enrichment
# ---------------------------------------------------------------------------

async def claude_enrich_analysis(incident: Incident, events: list, rule_based: dict) -> Optional[dict]:
    """
    Attempt to use Claude to produce a richer natural-language explanation.
    Always falls back to `rule_based` (returns None) on any failure so the
    caller can keep the deterministic result. Never raises.
    """
    if not ai_is_configured():
        return None

    event_summary = "\n".join(
        f"- {e.timestamp.isoformat()} {e.event_type} src={e.source_ip} target={e.target} user={e.username_involved}"
        for e in events
    )
    prompt = (
        "You are a SOC analyst assistant. Given the following synthetic, "
        "demo security events for an incident, write a concise, factual "
        "explanation. Clearly separate CONFIRMED EVIDENCE (only facts "
        "directly present in the events) from AI INFERENCE (your reasoned "
        "interpretation). Do not claim certainty. Respond ONLY with JSON: "
        '{"conclusion": str, "confirmed_evidence": [str,...], '
        '"inference": str, "confidence": int (0-100)}.\n\n'
        f"Incident category: {incident.attack_category}\n"
        f"Risk score: {incident.risk_score}\n"
        f"Events:\n{event_summary}"
    )

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": settings.ANTHROPIC_API_KEY,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": settings.ANTHROPIC_MODEL,
                    "max_tokens": 800,
                    "messages": [{"role": "user", "content": prompt}],
                },
            )
            resp.raise_for_status()
            data = resp.json()
            text_blocks = [b["text"] for b in data.get("content", []) if b.get("type") == "text"]
            raw_text = "\n".join(text_blocks).strip()
            cleaned = raw_text.replace("```json", "").replace("```", "").strip()
            parsed = json.loads(cleaned)
            parsed["source"] = AI_ASSISTED_LABEL
            parsed.setdefault("disclaimer",
                               "Confidence is an AI-generated estimate and must not be treated as proof.")
            return parsed
    except Exception:
        # Any failure (network, parsing, auth) -> safe fallback, no crash.
        return None
