from datetime import datetime
from typing import Optional, List, Any

from pydantic import BaseModel


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str
    role: str


class UserOut(BaseModel):
    id: str
    username: str
    role: str
    is_demo_account: bool

    class Config:
        from_attributes = True


class SecurityEventOut(BaseModel):
    id: str
    timestamp: datetime
    event_type: str
    source_ip: Optional[str]
    target: Optional[str]
    username_involved: Optional[str]
    severity: str
    details: Optional[str]
    is_demo_data: bool
    scenario_tag: Optional[str]

    class Config:
        from_attributes = True


class AlertOut(BaseModel):
    id: str
    event_id: str
    created_at: datetime
    alert_type: str
    severity: str
    description: Optional[str]
    incident_id: Optional[str]

    class Config:
        from_attributes = True


class IncidentSummaryOut(BaseModel):
    id: str
    created_at: datetime
    title: str
    attack_category: Optional[str]
    severity: str
    risk_score: int
    status: str
    decision: str
    source_ip: Optional[str]
    target: Optional[str]

    class Config:
        from_attributes = True


class IncidentDetailOut(BaseModel):
    id: str
    created_at: datetime
    updated_at: datetime
    title: str
    attack_category: Optional[str]
    severity: str
    risk_score: int
    risk_factors: List[Any] = []
    status: str
    decision: str
    correlation_reason: Optional[str]
    source_ip: Optional[str]
    target: Optional[str]
    time_window_start: Optional[datetime]
    time_window_end: Optional[datetime]
    attack_story: List[Any] = []
    ai_analysis: Optional[Any] = None
    ai_source: str
    recommendation: Optional[Any] = None

    class Config:
        from_attributes = True


class IncidentDecisionUpdate(BaseModel):
    decision: str  # TRUE_POSITIVE | FALSE_POSITIVE | NEEDS_INVESTIGATION


class ResponseActionOut(BaseModel):
    id: str
    incident_id: str
    created_at: datetime
    action_type: str
    reason: Optional[str]
    potential_impact: Optional[str]
    requires_approval: bool
    decision: str
    decided_by: Optional[str]
    decided_at: Optional[datetime]
    executed: bool
    executed_at: Optional[datetime]
    execution_status: Optional[str]
    is_simulated: bool

    class Config:
        from_attributes = True


class ResponseDecisionRequest(BaseModel):
    decision: str  # APPROVED | REJECTED | MORE_EVIDENCE_REQUESTED


class AuditLogOut(BaseModel):
    id: str
    seq: int
    timestamp: datetime
    username: Optional[str]
    event: str
    action: Optional[str]
    previous_hash: str
    current_hash: str

    class Config:
        from_attributes = True


class AuditVerifyOut(BaseModel):
    verified: bool
    total_records: int
    broken_at_record: Optional[str]
    message: str
    note: str


class AnalyticsOut(BaseModel):
    total_events: int
    active_incidents: int
    critical_incidents: int
    high_risk_incidents: int
    resolved_incidents: int
    false_positive_rate: float
    severity_distribution: dict
    attack_categories: dict
    threat_trend: List[dict]
