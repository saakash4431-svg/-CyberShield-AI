export type Role = "ADMIN" | "SECURITY_ANALYST" | "VIEWER";
export type Severity = "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
export type IncidentStatus = "OPEN" | "INVESTIGATING" | "RESOLVED" | "FALSE_POSITIVE";
export type IncidentDecision = "UNDETERMINED" | "TRUE_POSITIVE" | "FALSE_POSITIVE" | "NEEDS_INVESTIGATION";
export type ResponseDecision = "PENDING" | "APPROVED" | "REJECTED" | "MORE_EVIDENCE_REQUESTED";

export interface AuthUser {
  username: string;
  role: Role;
}

export interface SecurityEvent {
  id: string;
  timestamp: string;
  event_type: string;
  source_ip: string | null;
  target: string | null;
  username_involved: string | null;
  severity: Severity;
  details: string | null;
  is_demo_data: boolean;
  scenario_tag: string | null;
}

export interface Alert {
  id: string;
  event_id: string;
  created_at: string;
  alert_type: string;
  severity: Severity;
  description: string | null;
  incident_id: string | null;
}

export interface IncidentSummary {
  id: string;
  created_at: string;
  title: string;
  attack_category: string | null;
  severity: Severity;
  risk_score: number;
  status: IncidentStatus;
  decision: IncidentDecision;
  source_ip: string | null;
  target: string | null;
}

export interface RiskFactor {
  label: string;
  points: number;
}

export interface AttackStoryEvidence {
  event_id: string;
  timestamp: string;
  source_ip: string | null;
  target: string | null;
  event_type: string;
  details: string | null;
}

export interface AttackStoryStep {
  stage_number: number;
  title: string;
  summary: string;
  evidence_type: "CONFIRMED" | "AI_INFERENCE";
  evidence: AttackStoryEvidence[];
}

export interface AIAnalysis {
  conclusion: string;
  confirmed_evidence: string[];
  inference: string;
  confidence: number;
  source: string;
  disclaimer: string;
}

export interface Recommendation {
  action_type: string;
  action_label: string;
  reason: string;
  potential_impact: string;
  requires_approval: boolean;
  source: string;
}

export interface IncidentDetail extends IncidentSummary {
  updated_at: string;
  risk_factors: RiskFactor[];
  correlation_reason: string | null;
  time_window_start: string | null;
  time_window_end: string | null;
  attack_story: AttackStoryStep[];
  ai_analysis: AIAnalysis | null;
  ai_source: string;
  recommendation: Recommendation | null;
}

export interface ResponseAction {
  id: string;
  incident_id: string;
  created_at: string;
  action_type: string;
  reason: string | null;
  potential_impact: string | null;
  requires_approval: boolean;
  decision: ResponseDecision;
  decided_by: string | null;
  decided_at: string | null;
  executed: boolean;
  executed_at: string | null;
  execution_status: string | null;
  is_simulated: boolean;
}

export interface AuditLogEntry {
  id: string;
  seq: number;
  timestamp: string;
  username: string | null;
  event: string;
  action: string | null;
  previous_hash: string;
  current_hash: string;
}

export interface AuditVerifyResult {
  verified: boolean;
  total_records: number;
  broken_at_record: string | null;
  message: string;
  note: string;
}

export interface Analytics {
  total_events: number;
  active_incidents: number;
  critical_incidents: number;
  high_risk_incidents: number;
  resolved_incidents: number;
  false_positive_rate: number;
  severity_distribution: Record<string, number>;
  attack_categories: Record<string, number>;
  threat_trend: { date: string; events: number }[];
}
