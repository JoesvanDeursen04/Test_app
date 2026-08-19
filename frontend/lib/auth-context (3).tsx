"use client";

import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { api, clearToken, getToken, setToken } from "./api";
import type { Manager } from "./types";

interface AuthContextValue {
  manager: Manager | null;
  loading: boolean;
  login: (username: string, password: string) => Promise<void>;
  register: (username: string, email: string, password: string) => Promise<void>;
  logout: () => void;
  refreshManager: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [manager, setManager] = useState<Manager | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshManager = useCallback(async () => {
    if (!getToken()) {
      setManager(null);
      return;
    }
    try {
      setManager(await api.me());
    } catch {
      clearToken();
      setManager(null);
    }
  }, []);

  useEffect(() => {
    refreshManager().finally(() => setLoading(false));
    // Only run once on mount -- refreshManager is stable (useCallback, no deps).
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const login = useCallback(
    async (username: string, password: string) => {
      const { access_token } = await api.login(username, password);
      setToken(access_token);
      await refreshManager();
    },
    [refreshManager]
  );

  const register = useCallback(
    async (username: string, email: string, password: string) => {
      await api.register(username, email, password);
      await login(username, password);
    },
    [login]
  );

  const logout = useCallback(() => {
    clearToken();
    setManager(null);
  }, []);

  return (
    <AuthContext.Provider value={{ manager, loading, login, register, logout, refreshManager }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
