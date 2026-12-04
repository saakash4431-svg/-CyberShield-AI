import React, { createContext, useContext, useEffect, useState } from "react";
import { AuthUser } from "../types";
import { login as loginRequest } from "../services/endpoints";

interface AuthContextValue {
  user: AuthUser | null;
  isLoading: boolean;
  login: (username: string, password: string) => Promise<void>;
  logout: () => void;
  canApprove: boolean;
  isAdmin: boolean;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const stored = localStorage.getItem("cybershield_user");
    const token = localStorage.getItem("cybershield_token");
    if (stored && token) {
      setUser(JSON.parse(stored));
    }
    setIsLoading(false);
  }, []);

  async function login(username: string, password: string) {
    const { token, user: authUser } = await loginRequest(username, password);
    localStorage.setItem("cybershield_token", token);
    localStorage.setItem("cybershield_user", JSON.stringify(authUser));
    setUser(authUser);
  }

  function logout() {
    localStorage.removeItem("cybershield_token");
    localStorage.removeItem("cybershield_user");
    setUser(null);
  }

  const canApprove = user?.role === "ADMIN" || user?.role === "SECURITY_ANALYST";
  const isAdmin = user?.role === "ADMIN";

  return (
    <AuthContext.Provider value={{ user, isLoading, login, logout, canApprove, isAdmin }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
