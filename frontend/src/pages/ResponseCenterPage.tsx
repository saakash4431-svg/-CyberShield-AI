import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Panel } from "../components/Panel";
import { fetchAllResponses } from "../services/endpoints";
import { ResponseAction } from "../types";

const DECISION_STYLE: Record<string, string> = {
  PENDING: "bg-signal-amber/10 text-signal-amber border-signal-amber/30",
  APPROVED: "bg-signal-teal/10 text-signal-teal border-signal-teal/30",
  REJECTED: "bg-signal-red/10 text-signal-red border-signal-red/30",
  MORE_EVIDENCE_REQUESTED: "bg-signal-cyan/10 text-signal-cyan border-signal-cyan/30",
};

export function ResponseCenterPage() {
  const [responses, setResponses] = useState<ResponseAction[]>([]);

  useEffect(() => {
    fetchAllResponses().then(setResponses);
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-ink-100">Response Center</h1>
        <p className="mt-1 text-sm text-ink-500">
          All AI-recommended response actions and their human approval status. Every executed action here is a
          DEMO / SIMULATED RESPONSE — no real infrastructure is modified.
        </p>
      </div>

      <div className="space-y-3">
        {responses.map((r) => (
          <Panel key={r.id}>
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <div className="flex items-center gap-2">
                  <p className="font-semibold text-ink-100">{r.action_type.replace(/_/g, " ")}</p>
                  <span className={`rounded-md border px-2 py-0.5 text-xs font-semibold ${DECISION_STYLE[r.decision]}`}>
                    {r.decision.replace(/_/g, " ")}
                  </span>
                  {r.executed && (
                    <span className="rounded-md border border-signal-teal/30 bg-signal-teal/10 px-2 py-0.5 text-xs font-semibold text-signal-teal">
                      EXECUTED
                    </span>
                  )}
                </div>
                <p className="mt-1.5 text-sm text-ink-300">{r.reason}</p>
                <p className="mt-1 text-xs text-ink-500">Impact: {r.potential_impact}</p>
              </div>
              <Link to={`/incidents/${r.incident_id}`} className="text-xs font-medium text-signal-cyan hover:underline">
                View incident →
              </Link>
            </div>
            {r.executed && (
              <div className="mt-3 rounded-md border border-base-700 bg-base-900 px-3 py-2 text-xs text-ink-500">
                DEMO / SIMULATED RESPONSE · {r.execution_status} · executed {r.executed_at && new Date(r.executed_at).toLocaleString()}
              </div>
            )}
          </Panel>
        ))}
        {responses.length === 0 && (
          <Panel>
            <p className="py-10 text-center text-sm text-ink-500">No response actions yet.</p>
          </Panel>
        )}
      </div>
    </div>
  );
}
