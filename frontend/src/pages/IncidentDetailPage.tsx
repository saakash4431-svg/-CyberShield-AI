import React, { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { Panel } from "../components/Panel";
import { SeverityBadge, StatusBadge, EvidenceTag } from "../components/Badges";
import { useAuth } from "../hooks/useAuth";
import {
  fetchIncidentDetail, updateIncidentDecision, fetchResponsesForIncident, decideResponse, triggerAiAnalysis,
} from "../services/endpoints";
import { IncidentDetail, ResponseAction } from "../types";

function riskTone(score: number) {
  if (score >= 80) return "text-signal-crimson";
  if (score >= 60) return "text-signal-orange";
  if (score >= 30) return "text-signal-amber";
  return "text-signal-teal";
}

export function IncidentDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { canApprove } = useAuth();
  const [incident, setIncident] = useState<IncidentDetail | null>(null);
  const [responses, setResponses] = useState<ResponseAction[]>([]);
  const [expandedStage, setExpandedStage] = useState<number | null>(1);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  async function load() {
    if (!id) return;
    const [inc, resp] = await Promise.all([fetchIncidentDetail(id), fetchResponsesForIncident(id)]);
    setIncident(inc);
    setResponses(resp);
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  async function handleDecision(decision: string) {
    if (!id) return;
    setBusy(true);
    try {
      const updated = await updateIncidentDecision(id, decision);
      setIncident(updated);
      setNotice(`Incident marked as ${decision.replace(/_/g, " ")}.`);
    } finally {
      setBusy(false);
    }
  }

  async function handleResponseDecision(responseId: string, decision: string) {
    setBusy(true);
    try {
      await decideResponse(responseId, decision);
      await load();
      setNotice(
        decision === "APPROVED"
          ? "Response approved and executed as a DEMO / SIMULATED RESPONSE."
          : `Response ${decision.toLowerCase().replace(/_/g, " ")}.`
      );
    } finally {
      setBusy(false);
    }
  }

  async function handleReanalyze() {
    if (!id) return;
    setBusy(true);
    try {
      await triggerAiAnalysis(id);
      await load();
      setNotice("Analysis refreshed.");
    } finally {
      setBusy(false);
    }
  }

  if (!incident) {
    return <p className="text-sm text-ink-500">Loading incident...</p>;
  }

  const pendingResponse = responses.find((r) => r.decision === "PENDING");
  const decidedResponses = responses.filter((r) => r.decision !== "PENDING");

  return (
    <div className="space-y-6">
      <div>
        <Link to="/incidents" className="text-xs font-medium text-signal-cyan hover:underline">
          ← Back to incidents
        </Link>
      </div>

      {/* Incident Header */}
      <Panel>
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="flex items-center gap-3">
              <h1 className="text-xl font-bold text-ink-100">{incident.title}</h1>
              <SeverityBadge severity={incident.severity} />
              <StatusBadge status={incident.status} />
            </div>
            <p className="mt-1.5 text-sm text-ink-500">
              <span className="font-mono">{incident.id}</span> · Created {new Date(incident.created_at).toLocaleString()}
            </p>
          </div>
          <div className="text-right">
            <p className="text-xs font-medium text-ink-500">Risk Score</p>
            <p className={`text-4xl font-bold ${riskTone(incident.risk_score)}`}>{incident.risk_score}<span className="text-lg text-ink-500">/100</span></p>
          </div>
        </div>
        {incident.correlation_reason && (
          <div className="mt-4 rounded-lg border border-base-700 bg-base-900 p-4">
            <p className="text-xs font-medium text-ink-500">Correlation reason</p>
            <p className="mt-1 text-sm text-ink-300">{incident.correlation_reason}</p>
          </div>
        )}
      </Panel>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          {/* Attack Story */}
          <Panel title="Attack Story" subtitle="AI-reconstructed narrative of the incident">
            <div className="space-y-3">
              {incident.attack_story.map((step) => (
                <div key={step.stage_number} className="rounded-lg border border-base-700 bg-base-900">
                  <button
                    onClick={() => setExpandedStage(expandedStage === step.stage_number ? null : step.stage_number)}
                    className="focus-ring flex w-full items-center gap-3 px-4 py-3.5 text-left"
                  >
                    <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-base-800 text-xs font-bold text-ink-300">
                      {step.stage_number}
                    </span>
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-2">
                        <p className="text-sm font-semibold text-ink-100">{step.title}</p>
                        <EvidenceTag type={step.evidence_type} />
                      </div>
                      <p className="mt-0.5 text-xs text-ink-500">{step.summary}</p>
                    </div>
                    <span className="text-ink-500">{expandedStage === step.stage_number ? "−" : "+"}</span>
                  </button>
                  {expandedStage === step.stage_number && step.evidence.length > 0 && (
                    <div className="space-y-2 border-t border-base-700 px-4 py-3">
                      {step.evidence.map((ev) => (
                        <div key={ev.event_id} className="rounded-md bg-base-850 px-3 py-2 text-xs">
                          <div className="flex flex-wrap items-center gap-x-3 gap-y-1 font-mono text-ink-500">
                            <span>{ev.event_id}</span>
                            <span>{new Date(ev.timestamp).toLocaleTimeString()}</span>
                            {ev.source_ip && <span>src: {ev.source_ip}</span>}
                            {ev.target && <span>target: {ev.target}</span>}
                          </div>
                          <p className="mt-1 text-ink-300">{ev.details}</p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </Panel>

          {/* AI Analysis */}
          {incident.ai_analysis && (
            <Panel
              title="AI Analysis"
              subtitle={incident.ai_source}
              actions={
                canApprove && (
                  <button onClick={handleReanalyze} disabled={busy} className="focus-ring rounded-md border border-base-600 px-3 py-1.5 text-xs font-medium text-ink-300 hover:bg-base-800 disabled:opacity-50">
                    Re-analyze
                  </button>
                )
              }
            >
              <div className="space-y-4">
                <div>
                  <p className="text-xs font-medium text-ink-500">Conclusion</p>
                  <p className="mt-1 text-sm font-medium text-ink-100">{incident.ai_analysis.conclusion}</p>
                </div>
                <div>
                  <p className="text-xs font-medium text-ink-500">Confirmed evidence</p>
                  <ul className="mt-1.5 space-y-1">
                    {incident.ai_analysis.confirmed_evidence.map((e, idx) => (
                      <li key={idx} className="flex items-start gap-2 text-sm text-ink-300">
                        <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-signal-teal" />
                        {e}
                      </li>
                    ))}
                  </ul>
                </div>
                <div>
                  <p className="text-xs font-medium text-ink-500">AI inference</p>
                  <p className="mt-1 text-sm text-ink-300">{incident.ai_analysis.inference}</p>
                </div>
                <div className="flex items-center gap-3 rounded-lg border border-base-700 bg-base-900 px-4 py-3">
                  <div className="flex-1">
                    <div className="h-2 w-full overflow-hidden rounded-full bg-base-700">
                      <div className="h-full rounded-full bg-signal-cyan" style={{ width: `${incident.ai_analysis.confidence}%` }} />
                    </div>
                  </div>
                  <span className="text-sm font-semibold text-signal-cyan">{incident.ai_analysis.confidence}%</span>
                </div>
                <p className="text-xs italic text-ink-500">{incident.ai_analysis.disclaimer}</p>
              </div>
            </Panel>
          )}

          {/* Risk Factors */}
          <Panel title="Risk Factors" subtitle="Transparent scoring breakdown">
            <div className="space-y-2">
              {incident.risk_factors.map((f, idx) => (
                <div key={idx} className="flex items-center justify-between rounded-lg bg-base-900 px-4 py-2.5 text-sm">
                  <span className="text-ink-300">{f.label}</span>
                  <span className="font-mono font-semibold text-signal-cyan">+{f.points}</span>
                </div>
              ))}
            </div>
          </Panel>
        </div>

        <div className="space-y-6">
          {/* Recommended Response */}
          {incident.recommendation && (
            <Panel title="Recommended Response">
              <div className="space-y-3">
                <div>
                  <p className="text-xs font-medium text-ink-500">Action</p>
                  <p className="mt-1 text-sm font-medium text-ink-100">{incident.recommendation.action_label}</p>
                </div>
                <div>
                  <p className="text-xs font-medium text-ink-500">Reason</p>
                  <p className="mt-1 text-sm text-ink-300">{incident.recommendation.reason}</p>
                </div>
                <div>
                  <p className="text-xs font-medium text-ink-500">Potential impact</p>
                  <p className="mt-1 text-sm text-ink-300">{incident.recommendation.potential_impact}</p>
                </div>
                <div className="rounded-md border border-signal-amber/30 bg-signal-amber/10 px-3 py-2 text-xs text-signal-amber">
                  Human approval required before execution.
                </div>

                {pendingResponse && canApprove && (
                  <div className="flex gap-2 pt-2">
                    <button
                      onClick={() => handleResponseDecision(pendingResponse.id, "APPROVED")}
                      disabled={busy}
                      className="focus-ring flex-1 rounded-lg bg-signal-teal px-3 py-2 text-sm font-semibold text-base-950 hover:opacity-90 disabled:opacity-50"
                    >
                      Approve
                    </button>
                    <button
                      onClick={() => handleResponseDecision(pendingResponse.id, "REJECTED")}
                      disabled={busy}
                      className="focus-ring flex-1 rounded-lg border border-signal-red/40 px-3 py-2 text-sm font-semibold text-signal-red hover:bg-signal-red/10 disabled:opacity-50"
                    >
                      Reject
                    </button>
                  </div>
                )}
                {pendingResponse && canApprove && (
                  <button
                    onClick={() => handleResponseDecision(pendingResponse.id, "MORE_EVIDENCE_REQUESTED")}
                    disabled={busy}
                    className="focus-ring w-full rounded-lg border border-base-600 px-3 py-2 text-sm font-medium text-ink-300 hover:bg-base-800 disabled:opacity-50"
                  >
                    Request More Evidence
                  </button>
                )}
                {!pendingResponse && decidedResponses.length > 0 && (
                  <div className="space-y-2 pt-1">
                    {decidedResponses.map((r) => (
                      <div key={r.id} className="rounded-lg border border-base-700 bg-base-900 p-3 text-xs">
                        <div className="flex items-center justify-between">
                          <span className="font-semibold text-ink-100">{r.decision.replace(/_/g, " ")}</span>
                          {r.executed && <span className="rounded bg-signal-teal/10 px-1.5 py-0.5 text-signal-teal">EXECUTED</span>}
                        </div>
                        {r.executed && (
                          <p className="mt-1.5 text-ink-500">
                            DEMO / SIMULATED RESPONSE · {r.execution_status} · {r.executed_at && new Date(r.executed_at).toLocaleString()}
                          </p>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </Panel>
          )}

          {/* Human Decision on Incident */}
          <Panel title="Incident Decision" subtitle="Independent of the response decision above">
            <p className="mb-3 text-xs text-ink-500">
              Rejecting a response recommendation does not automatically mean this incident is a false positive.
            </p>
            <div className="grid grid-cols-1 gap-2">
              {["TRUE_POSITIVE", "NEEDS_INVESTIGATION", "FALSE_POSITIVE"].map((d) => (
                <button
                  key={d}
                  onClick={() => handleDecision(d)}
                  disabled={busy || !canApprove}
                  className={`focus-ring rounded-lg border px-3 py-2 text-sm font-medium transition-colors disabled:opacity-40 ${
                    incident.decision === d
                      ? "border-signal-teal/50 bg-signal-teal/10 text-signal-teal"
                      : "border-base-600 text-ink-300 hover:bg-base-800"
                  }`}
                >
                  {d.replace(/_/g, " ")}
                </button>
              ))}
            </div>
          </Panel>

          {notice && (
            <div className="rounded-lg border border-signal-cyan/30 bg-signal-cyan/10 px-4 py-2.5 text-xs text-signal-cyan">
              {notice}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
