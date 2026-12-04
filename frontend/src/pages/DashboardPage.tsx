import React, { useEffect, useState } from "react";
import {
  LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid,
  PieChart, Pie, Cell, BarChart, Bar,
} from "recharts";
import { Panel, StatTile } from "../components/Panel";
import { SeverityBadge, StatusBadge } from "../components/Badges";
import { useAuth } from "../hooks/useAuth";
import {
  fetchAnalytics, fetchIncidents, loadDemoData, resetDemoData, fetchAiStatus,
} from "../services/endpoints";
import { Analytics, IncidentSummary } from "../types";
import { Link } from "react-router-dom";

const SEVERITY_COLORS: Record<string, string> = {
  LOW: "#3ecf9e", MEDIUM: "#e0a13e", HIGH: "#e0793e", CRITICAL: "#c2385a",
};

export function DashboardPage() {
  const { canApprove } = useAuth();
  const [analytics, setAnalytics] = useState<Analytics | null>(null);
  const [incidents, setIncidents] = useState<IncidentSummary[]>([]);
  const [aiStatus, setAiStatus] = useState<{ ai_configured: boolean; mode: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  async function loadAll() {
    const [a, i, s] = await Promise.all([fetchAnalytics(), fetchIncidents(), fetchAiStatus()]);
    setAnalytics(a);
    setIncidents(i);
    setAiStatus(s);
  }

  useEffect(() => {
    loadAll();
  }, []);

  async function handleLoadDemo() {
    setBusy(true);
    setMessage(null);
    try {
      const res = await loadDemoData();
      setMessage(
        res.status === "loaded"
          ? `Demo scenario loaded: ${res.events_created} events, ${res.incidents_created} incidents created.`
          : res.message
      );
      await loadAll();
    } finally {
      setBusy(false);
    }
  }

  async function handleResetDemo() {
    setBusy(true);
    setMessage(null);
    try {
      await resetDemoData();
      setMessage("Demo data reset. Load Demo Data to generate a fresh scenario.");
      await loadAll();
    } finally {
      setBusy(false);
    }
  }

  const severityData = analytics
    ? Object.entries(analytics.severity_distribution).map(([name, value]) => ({ name, value }))
    : [];

  const categoryData = analytics
    ? Object.entries(analytics.attack_categories).map(([name, value]) => ({ name, value }))
    : [];

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold text-ink-100">Security Operations Dashboard</h1>
          <p className="mt-1 text-sm text-ink-500">
            {aiStatus ? aiStatus.mode : "Loading AI engine status..."}
          </p>
        </div>
        {canApprove && (
          <div className="flex gap-2">
            <button
              onClick={handleLoadDemo}
              disabled={busy}
              className="focus-ring rounded-lg bg-signal-teal px-4 py-2 text-sm font-semibold text-base-950 hover:opacity-90 disabled:opacity-50"
            >
              Load Demo Data
            </button>
            <button
              onClick={handleResetDemo}
              disabled={busy}
              className="focus-ring rounded-lg border border-base-600 px-4 py-2 text-sm font-semibold text-ink-300 hover:bg-base-800 disabled:opacity-50"
            >
              Reset Demo
            </button>
          </div>
        )}
      </div>

      {message && (
        <div className="rounded-lg border border-signal-cyan/30 bg-signal-cyan/10 px-4 py-2.5 text-sm text-signal-cyan">
          {message}
        </div>
      )}

      {analytics && (
        <div className="grid grid-cols-2 gap-4 md:grid-cols-3 lg:grid-cols-6">
          <StatTile label="Total Events" value={analytics.total_events} />
          <StatTile label="Active Incidents" value={analytics.active_incidents} tone="high" />
          <StatTile label="Critical Incidents" value={analytics.critical_incidents} tone="critical" />
          <StatTile label="High Risk" value={analytics.high_risk_incidents} tone="high" />
          <StatTile label="Resolved" value={analytics.resolved_incidents} tone="good" />
          <StatTile label="False Positive Rate" value={`${analytics.false_positive_rate}%`} />
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Panel title="Threat Activity Trend" subtitle="Security events over the last 7 days" className="lg:col-span-2">
          <ResponsiveContainer width="100%" height={240}>
            <LineChart data={analytics?.threat_trend || []}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e273a" />
              <XAxis dataKey="date" tick={{ fill: "#7c88ab", fontSize: 11 }} tickFormatter={(d) => d.slice(5)} />
              <YAxis tick={{ fill: "#7c88ab", fontSize: 11 }} allowDecimals={false} />
              <Tooltip contentStyle={{ background: "#121826", border: "1px solid #1e273a", borderRadius: 8, fontSize: 12 }} />
              <Line type="monotone" dataKey="events" stroke="#4fb8e0" strokeWidth={2} dot={{ r: 3 }} />
            </LineChart>
          </ResponsiveContainer>
        </Panel>

        <Panel title="Severity Distribution">
          <ResponsiveContainer width="100%" height={240}>
            <PieChart>
              <Pie data={severityData} dataKey="value" nameKey="name" innerRadius={50} outerRadius={80} paddingAngle={3}>
                {severityData.map((entry) => (
                  <Cell key={entry.name} fill={SEVERITY_COLORS[entry.name] || "#3d4a6b"} />
                ))}
              </Pie>
              <Tooltip contentStyle={{ background: "#121826", border: "1px solid #1e273a", borderRadius: 8, fontSize: 12 }} />
            </PieChart>
          </ResponsiveContainer>
          <div className="mt-2 flex flex-wrap justify-center gap-3">
            {severityData.map((d) => (
              <div key={d.name} className="flex items-center gap-1.5 text-xs text-ink-300">
                <span className="h-2 w-2 rounded-full" style={{ background: SEVERITY_COLORS[d.name] }} />
                {d.name} ({d.value})
              </div>
            ))}
          </div>
        </Panel>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Panel title="Attack Categories" className="lg:col-span-1">
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={categoryData} layout="vertical" margin={{ left: 10 }}>
              <XAxis type="number" tick={{ fill: "#7c88ab", fontSize: 11 }} allowDecimals={false} />
              <YAxis dataKey="name" type="category" width={140} tick={{ fill: "#aeb8d1", fontSize: 10 }} />
              <Tooltip contentStyle={{ background: "#121826", border: "1px solid #1e273a", borderRadius: 8, fontSize: 12 }} />
              <Bar dataKey="value" fill="#4fb8e0" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Panel>

        <Panel title="Recent Incidents" className="lg:col-span-2" actions={<Link to="/incidents" className="text-xs font-medium text-signal-cyan hover:underline">View all</Link>}>
          <div className="space-y-2">
            {incidents.slice(0, 5).map((inc) => (
              <Link
                key={inc.id}
                to={`/incidents/${inc.id}`}
                className="focus-ring flex items-center justify-between rounded-lg border border-base-700 bg-base-900 px-4 py-3 text-sm hover:border-signal-teal/40"
              >
                <div className="min-w-0 flex-1">
                  <p className="truncate font-medium text-ink-100">{inc.title}</p>
                  <p className="mt-0.5 text-xs text-ink-500">{inc.attack_category}</p>
                </div>
                <div className="flex shrink-0 items-center gap-3">
                  <span className="text-xs font-mono text-ink-500">Risk {inc.risk_score}</span>
                  <SeverityBadge severity={inc.severity} />
                  <StatusBadge status={inc.status} />
                </div>
              </Link>
            ))}
            {incidents.length === 0 && (
              <p className="py-8 text-center text-sm text-ink-500">
                No incidents yet. {canApprove ? "Click Load Demo Data to generate a scenario." : "Ask an analyst to load demo data."}
              </p>
            )}
          </div>
        </Panel>
      </div>
    </div>
  );
}
