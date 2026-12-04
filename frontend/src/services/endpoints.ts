import { api } from "./api";
import {
  Alert, AuditLogEntry, AuditVerifyResult, Analytics, AuthUser,
  IncidentDetail, IncidentSummary, ResponseAction, SecurityEvent,
} from "../types";

export async function login(username: string, password: string): Promise<{ token: string; user: AuthUser }> {
  const res = await api.post("/api/auth/login", { username, password });
  return { token: res.data.access_token, user: { username: res.data.username, role: res.data.role } };
}

export async function fetchEvents(limit = 200): Promise<SecurityEvent[]> {
  const res = await api.get("/api/events", { params: { limit } });
  return res.data;
}

export async function uploadLogFile(file: File): Promise<any> {
  const form = new FormData();
  form.append("file", file);
  const res = await api.post("/api/events/upload", form, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return res.data;
}

export async function fetchAlerts(limit = 200): Promise<Alert[]> {
  const res = await api.get("/api/alerts", { params: { limit } });
  return res.data;
}

export async function fetchIncidents(status?: string): Promise<IncidentSummary[]> {
  const res = await api.get("/api/incidents", { params: status ? { status } : {} });
  return res.data;
}

export async function fetchIncidentDetail(id: string): Promise<IncidentDetail> {
  const res = await api.get(`/api/incidents/${id}`);
  return res.data;
}

export async function updateIncidentDecision(id: string, decision: string): Promise<IncidentDetail> {
  const res = await api.put(`/api/incidents/${id}/decision`, { decision });
  return res.data;
}

export async function fetchResponsesForIncident(incidentId: string): Promise<ResponseAction[]> {
  const res = await api.get(`/api/responses/incident/${incidentId}`);
  return res.data;
}

export async function fetchAllResponses(): Promise<ResponseAction[]> {
  const res = await api.get("/api/responses");
  return res.data;
}

export async function decideResponse(responseId: string, decision: string): Promise<ResponseAction> {
  const res = await api.put(`/api/responses/${responseId}/decision`, { decision });
  return res.data;
}

export async function fetchAuditLogs(limit = 300): Promise<AuditLogEntry[]> {
  const res = await api.get("/api/audit", { params: { limit } });
  return res.data;
}

export async function verifyAuditChain(): Promise<AuditVerifyResult> {
  const res = await api.get("/api/audit/verify");
  return res.data;
}

export async function fetchAnalytics(): Promise<Analytics> {
  const res = await api.get("/api/analytics");
  return res.data;
}

export async function loadDemoData(): Promise<any> {
  const res = await api.post("/api/demo/load");
  return res.data;
}

export async function resetDemoData(): Promise<any> {
  const res = await api.post("/api/demo/reset");
  return res.data;
}

export async function fetchAiStatus(): Promise<{ ai_configured: boolean; mode: string }> {
  const res = await api.get("/api/ai/status");
  return res.data;
}

export async function triggerAiAnalysis(incidentId: string): Promise<any> {
  const res = await api.post(`/api/ai/analyze/${incidentId}`);
  return res.data;
}
