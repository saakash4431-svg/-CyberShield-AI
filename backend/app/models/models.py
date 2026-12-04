import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Column, String, Integer, Float, DateTime, ForeignKey, Boolean, Text, Enum
)
from sqlalchemy.orm import relationship

from app.database import Base


def gen_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10]}"


def utcnow():
    return datetime.now(timezone.utc)


class RoleEnum(str, enum.Enum):
    ADMIN = "ADMIN"
    SECURITY_ANALYST = "SECURITY_ANALYST"
    VIEWER = "VIEWER"


class SeverityEnum(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class IncidentStatusEnum(str, enum.Enum):
    OPEN = "OPEN"
    INVESTIGATING = "INVESTIGATING"
    RESOLVED = "RESOLVED"
    FALSE_POSITIVE = "FALSE_POSITIVE"


class IncidentDecisionEnum(str, enum.Enum):
    UNDETERMINED = "UNDETERMINED"
    TRUE_POSITIVE = "TRUE_POSITIVE"
    FALSE_POSITIVE = "FALSE_POSITIVE"
    NEEDS_INVESTIGATION = "NEEDS_INVESTIGATION"


class ResponseDecisionEnum(str, enum.Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    MORE_EVIDENCE_REQUESTED = "MORE_EVIDENCE_REQUESTED"


class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, default=lambda: gen_id("usr"))
    username = Column(String, unique=True, nullable=False, index=True)
    hashed_password = Column(String, nullable=False)
    role = Column(Enum(RoleEnum), nullable=False, default=RoleEnum.VIEWER)
    is_demo_account = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow)


class SecurityEvent(Base):
    __tablename__ = "security_events"
    id = Column(String, primary_key=True, default=lambda: gen_id("evt"))
    timestamp = Column(DateTime, default=utcnow, index=True)
    event_type = Column(String, nullable=False)  # e.g. FAILED_LOGIN, SUCCESSFUL_LOGIN, FILE_ACCESS, NETWORK_ACTIVITY, PORT_SCAN
    source_ip = Column(String, nullable=True)
    target = Column(String, nullable=True)
    username_involved = Column(String, nullable=True)
    severity = Column(Enum(SeverityEnum), default=SeverityEnum.LOW)
    details = Column(Text, nullable=True)
    is_demo_data = Column(Boolean, default=False)
    scenario_tag = Column(String, nullable=True)

    alerts = relationship("Alert", back_populates="event", cascade="all, delete-orphan")


class Alert(Base):
    __tablename__ = "alerts"
    id = Column(String, primary_key=True, default=lambda: gen_id("alr"))
    event_id = Column(String, ForeignKey("security_events.id"), nullable=False)
    created_at = Column(DateTime, default=utcnow)
    alert_type = Column(String, nullable=False)
    severity = Column(Enum(SeverityEnum), default=SeverityEnum.LOW)
    description = Column(Text, nullable=True)
    incident_id = Column(String, ForeignKey("incidents.id"), nullable=True)
    is_demo_data = Column(Boolean, default=False)

    event = relationship("SecurityEvent", back_populates="alerts")
    incident = relationship("Incident", back_populates="alerts")


class Incident(Base):
    __tablename__ = "incidents"
    id = Column(String, primary_key=True, default=lambda: gen_id("inc"))
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)
    title = Column(String, nullable=False)
    attack_category = Column(String, nullable=True)
    severity = Column(Enum(SeverityEnum), default=SeverityEnum.LOW)
    risk_score = Column(Integer, default=0)
    risk_factors_json = Column(Text, nullable=True)  # JSON list of {label, points}
    status = Column(Enum(IncidentStatusEnum), default=IncidentStatusEnum.OPEN)
    decision = Column(Enum(IncidentDecisionEnum), default=IncidentDecisionEnum.UNDETERMINED)
    correlation_reason = Column(Text, nullable=True)
    source_ip = Column(String, nullable=True)
    target = Column(String, nullable=True)
    time_window_start = Column(DateTime, nullable=True)
    time_window_end = Column(DateTime, nullable=True)

    attack_story_json = Column(Text, nullable=True)  # JSON list of story steps
    ai_analysis_json = Column(Text, nullable=True)   # conclusion, evidence, inference, confidence
    ai_source = Column(String, default="Rule-Based Analysis")  # or "AI-Assisted Analysis"
    recommendation_json = Column(Text, nullable=True)  # action, reason, impact, requires_approval

    is_demo_data = Column(Boolean, default=False)

    alerts = relationship("Alert", back_populates="incident")
    evidence = relationship("IncidentEvidence", back_populates="incident", cascade="all, delete-orphan")
    responses = relationship("ResponseAction", back_populates="incident", cascade="all, delete-orphan")


class IncidentEvidence(Base):
    __tablename__ = "incident_evidence"
    id = Column(String, primary_key=True, default=lambda: gen_id("evd"))
    incident_id = Column(String, ForeignKey("incidents.id"), nullable=False)
    story_step_index = Column(Integer, nullable=False)
    event_id = Column(String, ForeignKey("security_events.id"), nullable=True)
    evidence_type = Column(String, default="CONFIRMED")  # CONFIRMED | AI_INFERENCE
    description = Column(Text, nullable=True)

    incident = relationship("Incident", back_populates="evidence")


class ResponseAction(Base):
    __tablename__ = "response_actions"
    id = Column(String, primary_key=True, default=lambda: gen_id("rsp"))
    incident_id = Column(String, ForeignKey("incidents.id"), nullable=False)
    created_at = Column(DateTime, default=utcnow)
    action_type = Column(String, nullable=False)  # BLOCK_IP, ISOLATE_DEVICE, DISABLE_ACCOUNT
    reason = Column(Text, nullable=True)
    potential_impact = Column(Text, nullable=True)
    requires_approval = Column(Boolean, default=True)
    decision = Column(Enum(ResponseDecisionEnum), default=ResponseDecisionEnum.PENDING)
    decided_by = Column(String, ForeignKey("users.id"), nullable=True)
    decided_at = Column(DateTime, nullable=True)
    executed = Column(Boolean, default=False)
    executed_at = Column(DateTime, nullable=True)
    execution_status = Column(String, nullable=True)  # SUCCESS
    is_simulated = Column(Boolean, default=True)

    incident = relationship("Incident", back_populates="responses")


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(String, primary_key=True, default=lambda: gen_id("aud"))
    seq = Column(Integer, nullable=False, unique=True, index=True)
    timestamp = Column(DateTime, default=utcnow)
    user_id = Column(String, ForeignKey("users.id"), nullable=True)
    username = Column(String, nullable=True)
    event = Column(String, nullable=False)
    action = Column(String, nullable=True)
    metadata_json = Column(Text, nullable=True)
    previous_hash = Column(String, nullable=False)
    current_hash = Column(String, nullable=False)
