"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, getStoredToken } from "@/lib/api";
import type { AuthSession, RolePolicy, User } from "@/lib/types";

interface AuthContextValue {
  user: User | null;
  policy: RolePolicy | null;
  loading: boolean;
  error: string | null;
  switchRole: (role: string) => Promise<void>;
  refreshAuth: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [session, setSession] = useState<AuthSession | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refreshAuth = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const token = getStoredToken();
      if (token) {
        const me = await api.getMe();
        setSession(me);
      } else {
        const switched = await api.switchDemoRole("front_desk");
        setSession(switched);
      }
    } catch {
      try {
        const switched = await api.switchDemoRole("front_desk");
        setSession(switched);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Unable to connect to backend API");
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshAuth();
  }, [refreshAuth]);

  const switchRole = useCallback(async (role: string) => {
    setLoading(true);
    setError(null);
    try {
      const next = await api.switchDemoRole(role);
      setSession(next);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to switch role");
    } finally {
      setLoading(false);
    }
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user: session?.user ?? null,
        policy: session?.policy ?? null,
        loading,
        error,
        switchRole,
        refreshAuth,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
