import React from "react";
import { NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { ShieldMark } from "./ShieldMark";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", icon: "grid" },
  { to: "/events", label: "Security Events", icon: "activity" },
  { to: "/alerts", label: "Alerts", icon: "bell" },
  { to: "/incidents", label: "Incidents", icon: "shield-alert" },
  { to: "/responses", label: "Response Center", icon: "check-square" },
  { to: "/audit", label: "Audit Logs", icon: "list" },
  { to: "/analytics", label: "Analytics", icon: "bar-chart" },
  { to: "/settings", label: "Settings", icon: "settings" },
];

const ICONS: Record<string, React.ReactNode> = {
  grid: <path d="M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z" />,
  activity: <path d="M3 12h4l2 8 4-16 2 8h6" />,
  bell: <path d="M12 3a5 5 0 00-5 5v3l-2 4h14l-2-4V8a5 5 0 00-5-5zM9.5 20a2.5 2.5 0 005 0" />,
  "shield-alert": <path d="M12 2l8 3v6c0 5-3.5 9-8 11-4.5-2-8-6-8-11V5l8-3zM12 8v5M12 16h.01" />,
  "check-square": <path d="M9 12l2 2 4-4M4 5h16v14H4z" />,
  list: <path d="M8 5h13M8 12h13M8 19h13M3 5h.01M3 12h.01M3 19h.01" />,
  "bar-chart": <path d="M4 20V10M12 20V4M20 20v-6" />,
  settings: <path d="M12 15a3 3 0 100-6 3 3 0 000 6zM19.4 15a1.65 1.65 0 00.33 1.82l.06.06a2 2 0 11-2.83 2.83l-.06-.06a1.65 1.65 0 00-1.82-.33 1.65 1.65 0 00-1 1.51V21a2 2 0 11-4 0v-.09A1.65 1.65 0 009 19.4a1.65 1.65 0 00-1.82.33l-.06.06a2 2 0 11-2.83-2.83l.06-.06A1.65 1.65 0 004.6 15a1.65 1.65 0 00-1.51-1H3a2 2 0 110-4h.09A1.65 1.65 0 004.6 9a1.65 1.65 0 00-.33-1.82l-.06-.06a2 2 0 112.83-2.83l.06.06A1.65 1.65 0 009 4.6a1.65 1.65 0 001-1.51V3a2 2 0 114 0v.09A1.65 1.65 0 0015 4.6a1.65 1.65 0 001.82-.33l.06-.06a2 2 0 112.83 2.83l-.06.06A1.65 1.65 0 0019.4 9c.36.15.68.4.92.73" />,
};

function Icon({ name }: { name: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" className="h-4 w-4 shrink-0">
      {ICONS[name]}
    </svg>
  );
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    navigate("/login");
  }

  return (
    <div className="flex min-h-screen bg-base-950">
      <aside className="flex w-64 shrink-0 flex-col border-r border-base-700 bg-base-900">
        <div className="flex items-center gap-2.5 border-b border-base-700 px-5 py-5">
          <ShieldMark className="h-7 w-7" />
          <div>
            <p className="text-sm font-bold leading-none text-ink-100">CyberShield AI</p>
            <p className="mt-1 text-[11px] leading-none text-ink-500">Cyber Resilience Platform</p>
          </div>
        </div>
        <nav className="flex-1 space-y-0.5 px-3 py-4">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className={({ isActive }) =>
                `focus-ring flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-signal-teal/10 text-signal-teal"
                    : "text-ink-300 hover:bg-base-800 hover:text-ink-100"
                }`
              }
            >
              <Icon name={item.icon} />
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div className="border-t border-base-700 px-5 py-4">
          <p className="text-xs font-semibold text-ink-100">{user?.username}</p>
          <p className="mt-0.5 text-[11px] text-ink-500">{user?.role.replace(/_/g, " ")}</p>
          <button
            onClick={handleLogout}
            className="focus-ring mt-3 w-full rounded-lg border border-base-700 px-3 py-1.5 text-xs font-medium text-ink-300 hover:bg-base-800 hover:text-ink-100"
          >
            Sign out
          </button>
        </div>
      </aside>
      <main className="flex-1 overflow-y-auto">
        <div className="mx-auto max-w-[1400px] px-8 py-8">{children}</div>
      </main>
    </div>
  );
}
