import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Panel } from "../components/Panel";
import { SeverityBadge } from "../components/Badges";
import { fetchAlerts } from "../services/endpoints";
import { Alert } from "../types";

export function AlertsPage() {
  const [alerts, setAlerts] = useState<Alert[]>([]);

  useEffect(() => {
    fetchAlerts(300).then(setAlerts);
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-ink-100">Alerts</h1>
        <p className="mt-1 text-sm text-ink-500">
          Individual detections. Related alerts are grouped into incidents automatically by the correlation engine.
        </p>
      </div>

      <Panel>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-base-700 text-xs uppercase tracking-wide text-ink-500">
                <th className="pb-2.5 pr-4 font-medium">Created</th>
                <th className="pb-2.5 pr-4 font-medium">Type</th>
                <th className="pb-2.5 pr-4 font-medium">Description</th>
                <th className="pb-2.5 pr-4 font-medium">Severity</th>
                <th className="pb-2.5 pr-4 font-medium">Incident</th>
              </tr>
            </thead>
            <tbody>
              {alerts.map((a) => (
                <tr key={a.id} className="border-b border-base-700/50 last:border-0">
                  <td className="py-2.5 pr-4 font-mono text-xs text-ink-300">{new Date(a.created_at).toLocaleString()}</td>
                  <td className="py-2.5 pr-4 text-ink-100">{a.alert_type.replace(/_/g, " ")}</td>
                  <td className="py-2.5 pr-4 text-ink-300">{a.description}</td>
                  <td className="py-2.5 pr-4"><SeverityBadge severity={a.severity} /></td>
                  <td className="py-2.5 pr-4">
                    {a.incident_id ? (
                      <Link to={`/incidents/${a.incident_id}`} className="text-signal-cyan hover:underline">
                        View incident
                      </Link>
                    ) : (
                      <span className="text-ink-500">Unassigned</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {alerts.length === 0 && (
            <p className="py-10 text-center text-sm text-ink-500">No alerts yet. Load demo data from the Dashboard.</p>
          )}
        </div>
      </Panel>
    </div>
  );
}
