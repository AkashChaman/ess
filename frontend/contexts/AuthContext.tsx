"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

import { apiClient, refreshAccessToken } from "@/lib/api-client";
import { setAccessToken, setUnauthorizedHandler } from "@/lib/token-store";
import type { EmployeeProfile, TokenResponse } from "@/lib/types";

interface AuthContextValue {
  user: EmployeeProfile | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<EmployeeProfile>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

async function fetchProfile(): Promise<EmployeeProfile> {
  const res = await apiClient.get<EmployeeProfile>("/employees/me");
  return res.data;
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<EmployeeProfile | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const logout = useCallback(async () => {
    try {
      await apiClient.post("/auth/logout");
    } finally {
      setAccessToken(null);
      setUser(null);
    }
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(() => setUser(null));

    refreshAccessToken()
      .then(fetchProfile)
      .then(setUser)
      .catch(() => {
        setUser(null);
      })
      .finally(() => {
        setIsLoading(false);
      });

    return () => setUnauthorizedHandler(null);
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const res = await apiClient.post<TokenResponse>("/auth/login", { email, password });
    setAccessToken(res.data.access_token);
    const profile = await fetchProfile();
    setUser(profile);
    return profile;
  }, []);

  const refreshUser = useCallback(async () => {
    setUser(await fetchProfile());
  }, []);

  const value = useMemo(
    () => ({ user, isLoading, login, logout, refreshUser }),
    [user, isLoading, login, logout, refreshUser]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return ctx;
}
