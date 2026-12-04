import React, { useEffect, useRef, useState } from "react";
import { Panel } from "../components/Panel";
import { SeverityBadge } from "../components/Badges";
import { fetchEvents, uploadLogFile } from "../services/endpoints";
import { SecurityEvent } from "../types";
import { useAuth } from "../hooks/useAuth";

export function EventsPage() {
  const { canApprove } = useAuth();
  const [events, setEvents] = useState<SecurityEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploadMsg, setUploadMsg] = useState<string | null>(null);
  const [uploadErr, setUploadErr] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  async function load() {
    setLoading(true);
    try {
      setEvents(await fetchEvents(300));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function handleFile(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadErr(null);
    setUploadMsg(null);
    try {
      const res = await uploadLogFile(file);
      setUploadMsg(`Ingested ${res.ingested_events} events, created ${res.incidents_created} incident(s).`);
      await load();
    } catch (err: any) {
      setUploadErr(err?.response?.data?.detail || "Upload failed.");
    } finally {
      if (fileRef.current) fileRef.current.value = "";
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold text-ink-100">Security Events</h1>
          <p className="mt-1 text-sm text-ink-500">Raw ingested telemetry, most recent first.</p>
        </div>
        {canApprove && (
          <label className="focus-ring cursor-pointer rounded-lg border border-base-600 px-4 py-2 text-sm font-semibold text-ink-300 hover:bg-base-800">
            Upload Log File (.csv / .json)
            <input ref={fileRef} type="file" accept=".csv,.json" className="hidden" onChange={handleFile} />
          </label>
        )}
      </div>

      {uploadMsg && <div className="rounded-lg border border-signal-teal/30 bg-signal-teal/10 px-4 py-2.5 text-sm text-signal-teal">{uploadMsg}</div>}
      {uploadErr && <div className="rounded-lg border border-signal-red/30 bg-signal-red/10 px-4 py-2.5 text-sm text-signal-red">{uploadErr}</div>}

      <Panel>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-base-700 text-xs uppercase tracking-wide text-ink-500">
                <th className="pb-2.5 pr-4 font-medium">Timestamp</th>
                <th className="pb-2.5 pr-4 font-medium">Type</th>
                <th className="pb-2.5 pr-4 font-medium">Source IP</th>
                <th className="pb-2.5 pr-4 font-medium">Target</th>
                <th className="pb-2.5 pr-4 font-medium">User</th>
                <th className="pb-2.5 pr-4 font-medium">Severity</th>
              </tr>
            </thead>
            <tbody>
              {events.map((e) => (
                <tr key={e.id} className="border-b border-base-700/50 last:border-0">
                  <td className="py-2.5 pr-4 font-mono text-xs text-ink-300">{new Date(e.timestamp).toLocaleString()}</td>
                  <td className="py-2.5 pr-4 text-ink-100">{e.event_type.replace(/_/g, " ")}</td>
                  <td className="py-2.5 pr-4 font-mono text-xs text-ink-300">{e.source_ip || "—"}</td>
                  <td className="py-2.5 pr-4 text-ink-300">{e.target || "—"}</td>
                  <td className="py-2.5 pr-4 text-ink-300">{e.username_involved || "—"}</td>
                  <td className="py-2.5 pr-4"><SeverityBadge severity={e.severity} /></td>
                </tr>
              ))}
            </tbody>
          </table>
          {!loading && events.length === 0 && (
            <p className="py-10 text-center text-sm text-ink-500">No events yet. Load demo data from the Dashboard.</p>
          )}
        </div>
      </Panel>
    </div>
  );
}
