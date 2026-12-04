import React, { useEffect, useState } from "react";
import { Panel } from "../components/Panel";
import { useAuth } from "../hooks/useAuth";
import { fetchAiStatus } from "../services/endpoints";

export function SettingsPage() {
  const { user, isAdmin } = useAuth();
  const [aiStatus, setAiStatus] = useState<{ ai_configured: boolean; mode: string } | null>(null);

  useEffect(() => {
    fetchAiStatus().then(setAiStatus);
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-ink-100">Settings</h1>
        <p className="mt-1 text-sm text-ink-500">Account, roles, and AI engine configuration.</p>
      </div>

      <Panel title="Account">
        <div className="grid grid-cols-2 gap-4 text-sm">
          <div>
            <p className="text-xs font-medium text-ink-500">Username</p>
            <p className="mt-1 text-ink-100">{user?.username}</p>
          </div>
          <div>
            <p className="text-xs font-medium text-ink-500">Role</p>
            <p className="mt-1 text-ink-100">{user?.role.replace(/_/g, " ")}</p>
          </div>
        </div>
      </Panel>

      <Panel title="AI Engine Status">
        <div className="flex items-center gap-3">
          <span className={`h-2.5 w-2.5 rounded-full ${aiStatus?.ai_configured ? "bg-signal-teal" : "bg-signal-amber"}`} />
          <p className="text-sm text-ink-100">{aiStatus?.mode || "Loading..."}</p>
        </div>
        <p className="mt-3 text-xs text-ink-500">
          CyberShield AI always works without an external AI provider. If no Anthropic API key is configured on the
          backend, the system automatically uses the deterministic rule-based analysis engine. Configuring
          <code className="mx-1 rounded bg-base-900 px-1.5 py-0.5 font-mono">ANTHROPIC_API_KEY</code>
          in the backend environment enables AI-Assisted Analysis for richer natural-language explanations.
        </p>
      </Panel>

      <Panel title="Roles &amp; Permissions">
        <div className="space-y-3 text-sm">
          <div className="rounded-lg border border-base-700 bg-base-900 p-3">
            <p className="font-semibold text-ink-100">ADMIN</p>
            <p className="mt-1 text-xs text-ink-500">Full access, manage settings, approve actions.</p>
          </div>
          <div className="rounded-lg border border-base-700 bg-base-900 p-3">
            <p className="font-semibold text-ink-100">SECURITY ANALYST</p>
            <p className="mt-1 text-xs text-ink-500">View events, investigate incidents, approve/reject responses, view audit trail.</p>
          </div>
          <div className="rounded-lg border border-base-700 bg-base-900 p-3">
            <p className="font-semibold text-ink-100">VIEWER</p>
            <p className="mt-1 text-xs text-ink-500">Read-only access. Cannot approve actions.</p>
          </div>
        </div>
        {!isAdmin && (
          <p className="mt-4 text-xs italic text-ink-500">Sign in as an admin to manage platform-wide settings.</p>
        )}
      </Panel>

      <Panel title="About this Proof of Concept">
        <p className="text-sm text-ink-300">
          CyberShield AI is a lightweight, explainable, human-controlled cyber-resilience and incident-investigation
          platform built for a hackathon. It is not a replacement for enterprise SIEM/SOAR platforms such as
          Microsoft Sentinel, Microsoft Defender, or Splunk. All attack scenarios use synthetic, fabricated demo data.
          No real network scanning, exploitation, or destructive actions are ever performed.
        </p>
      </Panel>
    </div>
  );
}
