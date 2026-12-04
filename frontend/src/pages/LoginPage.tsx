import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { ShieldMark } from "../components/ShieldMark";

const DEMO_ACCOUNTS = [
  { username: "admin", password: "Admin@123", role: "Admin" },
  { username: "analyst", password: "Analyst@123", role: "Security Analyst" },
  { username: "viewer", password: "Viewer@123", role: "Viewer" },
];

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await login(username, password);
      navigate("/");
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Login failed. Check your credentials.");
    } finally {
      setLoading(false);
    }
  }

  function fillDemo(u: string, p: string) {
    setUsername(u);
    setPassword(p);
    setError(null);
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-base-950 px-4">
      <div className="w-full max-w-md">
        <div className="mb-8 flex flex-col items-center text-center">
          <ShieldMark className="h-12 w-12" />
          <h1 className="mt-4 text-xl font-bold text-ink-100">CyberShield AI</h1>
          <p className="mt-1 text-sm text-ink-500">AI-Powered Cyber Resilience &amp; Incident Response</p>
        </div>

        <div className="rounded-xl border border-base-700 bg-base-850 p-7 shadow-panel">
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="mb-1.5 block text-xs font-medium text-ink-300">Username</label>
              <input
                className="focus-ring w-full rounded-lg border border-base-600 bg-base-900 px-3 py-2.5 text-sm text-ink-100 placeholder:text-ink-500"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="analyst"
                autoComplete="username"
                required
              />
            </div>
            <div>
              <label className="mb-1.5 block text-xs font-medium text-ink-300">Password</label>
              <input
                type="password"
                className="focus-ring w-full rounded-lg border border-base-600 bg-base-900 px-3 py-2.5 text-sm text-ink-100 placeholder:text-ink-500"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                autoComplete="current-password"
                required
              />
            </div>
            {error && (
              <div className="rounded-lg border border-signal-red/30 bg-signal-red/10 px-3 py-2 text-xs text-signal-red">
                {error}
              </div>
            )}
            <button
              type="submit"
              disabled={loading}
              className="focus-ring w-full rounded-lg bg-signal-teal px-4 py-2.5 text-sm font-semibold text-base-950 transition-opacity hover:opacity-90 disabled:opacity-50"
            >
              {loading ? "Signing in..." : "Sign in"}
            </button>
          </form>

          <div className="mt-6 border-t border-base-700 pt-5">
            <p className="mb-2.5 text-xs font-medium text-ink-500">Demo accounts</p>
            <div className="grid grid-cols-3 gap-2">
              {DEMO_ACCOUNTS.map((acc) => (
                <button
                  key={acc.username}
                  onClick={() => fillDemo(acc.username, acc.password)}
                  className="focus-ring rounded-lg border border-base-600 bg-base-900 px-2 py-2 text-center text-[11px] font-medium text-ink-300 hover:border-signal-teal/40 hover:text-signal-teal"
                  type="button"
                >
                  {acc.role}
                </button>
              ))}
            </div>
          </div>
        </div>
        <p className="mt-6 text-center text-[11px] text-ink-500">
          Hackathon Proof of Concept — synthetic demo data only. Not a production security system.
        </p>
      </div>
    </div>
  );
}
