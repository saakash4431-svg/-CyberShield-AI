import React, { useEffect, useState } from "react";
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid, LineChart, Line,
} from "recharts";
import { Panel, StatTile } from "../components/Panel";
import { fetchAnalytics } from "../services/endpoints";
import { Analytics } from "../types";

export function AnalyticsPage() {
  const [analytics, setAnalytics] = useState<Analytics | null>(null);

  useEffect(() => {
    fetchAnalytics().then(setAnalytics);
  }, []);

  if (!analytics) return <p className="text-sm text-ink-500">Loading analytics...</p>;

  const categoryData = Object.entries(analytics.attack_categories).map(([name, value]) => ({ name, value }));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-ink-100">Analytics</h1>
        <p className="mt-1 text-sm text-ink-500">Aggregate view of detection and response effectiveness.</p>
      </div>

      <div className="grid grid-cols-2 gap-4 md:grid-cols-3 lg:grid-cols-6">
        <StatTile label="Total Events" value={analytics.total_events} />
        <StatTile label="Active Incidents" value={analytics.active_incidents} tone="high" />
        <StatTile label="Critical" value={analytics.critical_incidents} tone="critical" />
        <StatTile label="High Risk" value={analytics.high_risk_incidents} tone="high" />
        <StatTile label="Resolved" value={analytics.resolved_incidents} tone="good" />
        <StatTile label="False Positive Rate" value={`${analytics.false_positive_rate}%`} />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Panel title="Event Volume (7-day trend)">
          <ResponsiveContainer width="100%" height={260}>
            <LineChart data={analytics.threat_trend}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e273a" />
              <XAxis dataKey="date" tick={{ fill: "#7c88ab", fontSize: 11 }} tickFormatter={(d) => d.slice(5)} />
              <YAxis tick={{ fill: "#7c88ab", fontSize: 11 }} allowDecimals={false} />
              <Tooltip contentStyle={{ background: "#121826", border: "1px solid #1e273a", borderRadius: 8, fontSize: 12 }} />
              <Line type="monotone" dataKey="events" stroke="#3ecf9e" strokeWidth={2} dot={{ r: 3 }} />
            </LineChart>
          </ResponsiveContainer>
        </Panel>

        <Panel title="Incidents by Attack Category">
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={categoryData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e273a" />
              <XAxis dataKey="name" tick={{ fill: "#7c88ab", fontSize: 10 }} angle={-15} textAnchor="end" height={60} />
              <YAxis tick={{ fill: "#7c88ab", fontSize: 11 }} allowDecimals={false} />
              <Tooltip contentStyle={{ background: "#121826", border: "1px solid #1e273a", borderRadius: 8, fontSize: 12 }} />
              <Bar dataKey="value" fill="#4fb8e0" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Panel>
      </div>
    </div>
  );
}
