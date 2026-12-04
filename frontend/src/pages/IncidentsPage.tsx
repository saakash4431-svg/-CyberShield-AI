import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Panel } from "../components/Panel";
import { SeverityBadge, StatusBadge } from "../components/Badges";
import { fetchIncidents } from "../services/endpoints";
import { IncidentSummary } from "../types";

export function IncidentsPage() {
  const [incidents, setIncidents] = useState<IncidentSummary[]>([]);
  const [filter, setFilter] = useState<string>("");

  useEffect(() => {
    fetchIncidents().then(setIncidents);
  }, []);

  const filtered = filter ? incidents.filter((i) => i.status === filter) : incidents;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-ink-100">Incidents</h1>
          <p className="mt-1 text-sm text-ink-500">Correlated security incidents requiring analyst attention.</p>
        </div>
        <select
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          className="focus-ring rounded-lg border border-base-600 bg-base-900 px-3 py-2 text-sm text-ink-100"
        >
          <option value="">All statuses</option>
          <option value="OPEN">Open</option>
          <option value="INVESTIGATING">Investigating</option>
          <option value="RESOLVED">Resolved</option>
          <option value="FALSE_POSITIVE">False Positive</option>
        </select>
      </div>

      <div className="space-y-3">
        {filtered.map((inc) => (
          <Link
            key={inc.id}
            to={`/incidents/${inc.id}`}
            className="focus-ring block rounded-xl border border-base-700 bg-base-850 p-5 shadow-panel transition-colors hover:border-signal-teal/40"
          >
            <div className="flex items-start justify-between gap-4">
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-2">
                  <p className="font-semibold text-ink-100">{inc.title}</p>
                </div>
                <p className="mt-1 text-sm text-ink-500">{inc.attack_category}</p>
                <div className="mt-2 flex items-center gap-3 text-xs text-ink-500">
                  <span className="font-mono">{inc.id}</span>
                  <span>•</span>
                  <span>{new Date(inc.created_at).toLocaleString()}</span>
                  {inc.source_ip && (
                    <>
                      <span>•</span>
                      <span className="font-mono">{inc.source_ip}</span>
                    </>
                  )}
                </div>
              </div>
              <div className="flex shrink-0 flex-col items-end gap-2">
                <div className="flex items-center gap-2">
                  <span className="text-sm font-mono text-ink-300">Risk {inc.risk_score}</span>
                  <SeverityBadge severity={inc.severity} />
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge status={inc.status} />
                  {inc.decision !== "UNDETERMINED" && (
                    <span className="rounded-md border border-base-600 px-2 py-0.5 text-xs text-ink-300">
                      {inc.decision.replace(/_/g, " ")}
                    </span>
                  )}
                </div>
              </div>
            </div>
          </Link>
        ))}
        {filtered.length === 0 && (
          <Panel>
            <p className="py-10 text-center text-sm text-ink-500">No incidents match this filter.</p>
          </Panel>
        )}
      </div>
    </div>
  );
}
