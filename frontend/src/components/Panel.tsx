import React from "react";

export function Panel({
  title, subtitle, children, className = "", actions,
}: {
  title?: string;
  subtitle?: string;
  children: React.ReactNode;
  className?: string;
  actions?: React.ReactNode;
}) {
  return (
    <div className={`rounded-xl border border-base-700 bg-base-850 shadow-panel ${className}`}>
      {(title || actions) && (
        <div className="flex items-center justify-between border-b border-base-700 px-5 py-4">
          <div>
            {title && <h3 className="text-sm font-semibold text-ink-100">{title}</h3>}
            {subtitle && <p className="mt-0.5 text-xs text-ink-500">{subtitle}</p>}
          </div>
          {actions}
        </div>
      )}
      <div className="p-5">{children}</div>
    </div>
  );
}

export function StatTile({
  label, value, tone = "default", hint,
}: { label: string; value: string | number; tone?: "default" | "critical" | "high" | "good"; hint?: string }) {
  const toneClass = {
    default: "text-ink-100",
    critical: "text-signal-crimson",
    high: "text-signal-orange",
    good: "text-signal-teal",
  }[tone];
  return (
    <div className="rounded-xl border border-base-700 bg-base-850 p-5 shadow-panel">
      <p className="text-xs font-medium text-ink-500">{label}</p>
      <p className={`mt-2 text-3xl font-bold ${toneClass}`}>{value}</p>
      {hint && <p className="mt-1 text-xs text-ink-500">{hint}</p>}
    </div>
  );
}
