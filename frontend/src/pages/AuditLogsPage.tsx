import React, { useEffect, useState } from "react";
import { Panel } from "../components/Panel";
import { fetchAuditLogs, verifyAuditChain } from "../services/endpoints";
import { AuditLogEntry, AuditVerifyResult } from "../types";

export function AuditLogsPage() {
  const [logs, setLogs] = useState<AuditLogEntry[]>([]);
  const [verifyResult, setVerifyResult] = useState<AuditVerifyResult | null>(null);
  const [verifying, setVerifying] = useState(false);

  useEffect(() => {
    fetchAuditLogs(300).then(setLogs);
  }, []);

  async function handleVerify() {
    setVerifying(true);
    try {
      setVerifyResult(await verifyAuditChain());
    } finally {
      setVerifying(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-ink-100">Audit Logs</h1>
          <p className="mt-1 text-sm text-ink-500">
            Tamper-evident hash-chained audit trail. Each record's hash depends on the previous record's hash.
          </p>
        </div>
        <button
          onClick={handleVerify}
          disabled={verifying}
          className="focus-ring rounded-lg bg-signal-teal px-4 py-2 text-sm font-semibold text-base-950 hover:opacity-90 disabled:opacity-50"
        >
          {verifying ? "Verifying..." : "Verify Audit Integrity"}
        </button>
      </div>

      {verifyResult && (
        <div
          className={`rounded-lg border px-4 py-3 text-sm ${
            verifyResult.verified
              ? "border-signal-teal/30 bg-signal-teal/10 text-signal-teal"
              : "border-signal-red/30 bg-signal-red/10 text-signal-red"
          }`}
        >
          <p className="font-semibold">{verifyResult.message}</p>
          <p className="mt-1 text-xs opacity-80">
            {verifyResult.total_records} records checked. {verifyResult.note}
          </p>
        </div>
      )}

      <Panel>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-base-700 text-xs uppercase tracking-wide text-ink-500">
                <th className="pb-2.5 pr-4 font-medium">Seq</th>
                <th className="pb-2.5 pr-4 font-medium">Timestamp</th>
                <th className="pb-2.5 pr-4 font-medium">User</th>
                <th className="pb-2.5 pr-4 font-medium">Event</th>
                <th className="pb-2.5 pr-4 font-medium">Action</th>
                <th className="pb-2.5 pr-4 font-medium">Hash</th>
              </tr>
            </thead>
            <tbody>
              {logs.map((l) => (
                <tr key={l.id} className="border-b border-base-700/50 last:border-0">
                  <td className="py-2.5 pr-4 font-mono text-xs text-ink-500">{l.seq}</td>
                  <td className="py-2.5 pr-4 font-mono text-xs text-ink-300">{new Date(l.timestamp).toLocaleString()}</td>
                  <td className="py-2.5 pr-4 text-ink-300">{l.username || "system"}</td>
                  <td className="py-2.5 pr-4 text-ink-100">{l.event.replace(/_/g, " ")}</td>
                  <td className="py-2.5 pr-4 text-ink-300">{l.action?.replace(/_/g, " ") || "—"}</td>
                  <td className="py-2.5 pr-4 font-mono text-xs text-ink-500">{l.current_hash.slice(0, 12)}…</td>
                </tr>
              ))}
            </tbody>
          </table>
          {logs.length === 0 && <p className="py-10 text-center text-sm text-ink-500">No audit records yet.</p>}
        </div>
      </Panel>
    </div>
  );
}
