import React from "react";
import { Severity } from "../types";

const SEVERITY_STYLES: Record<Severity, string> = {
  LOW: "bg-signal-teal/10 text-signal-teal border-signal-teal/30",
  MEDIUM: "bg-signal-amber/10 text-signal-amber border-signal-amber/30",
  HIGH: "bg-signal-orange/10 text-signal-orange border-signal-orange/30",
  CRITICAL: "bg-signal-crimson/15 text-signal-crimson border-signal-crimson/40",
};

export function SeverityBadge({ severity }: { severity: Severity }) {
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-md border px-2 py-0.5 text-xs font-semibold ${SEVERITY_STYLES[severity]}`}>
      <span className="h-1.5 w-1.5 rounded-full bg-current" />
      {severity}
    </span>
  );
}

const STATUS_STYLES: Record<string, string> = {
  OPEN: "bg-signal-cyan/10 text-signal-cyan border-signal-cyan/30",
  INVESTIGATING: "bg-signal-amber/10 text-signal-amber border-signal-amber/30",
  RESOLVED: "bg-signal-teal/10 text-signal-teal border-signal-teal/30",
  FALSE_POSITIVE: "bg-ink-500/10 text-ink-500 border-ink-500/30",
};

export function StatusBadge({ status }: { status: string }) {
  const style = STATUS_STYLES[status] || STATUS_STYLES.OPEN;
  return (
    <span className={`inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-semibold ${style}`}>
      {status.replace(/_/g, " ")}
    </span>
  );
}

export function EvidenceTag({ type }: { type: "CONFIRMED" | "AI_INFERENCE" }) {
  if (type === "CONFIRMED") {
    return (
      <span className="inline-flex items-center gap-1 rounded border border-signal-teal/30 bg-signal-teal/10 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-signal-teal">
        Confirmed evidence
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded border border-signal-cyan/30 bg-signal-cyan/10 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-signal-cyan">
      AI inference
    </span>
  );
}
