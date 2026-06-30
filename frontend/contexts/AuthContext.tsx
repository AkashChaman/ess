"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

import { apiClient, refreshAccessToken } from "@/lib/api-client";
import { decodeAccessToken } from "@/lib/jwt";
import { setAccessToken, setUnauthorizedHandler } from "@/lib/token-store";
import type { Employee, TokenResponse } from "@/lib/types";

// Until Task 2.1 ships GET /employees/me, a page reload only has the
// refresh cookie to go on (the in-memory access token is gone), so the
// full Employee profile isn't available — only `id`/`role` decoded from the
// freshly-issued access token. A `login()` call always gets the full
// profile via the login response, so this only matters across reloads.
export type AuthUser = Pick<Employee, "id" | "role"> & Partial<Omit<Employee, "id" | "role">>;

interface AuthContextValue {
  user: AuthUser | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<Employee>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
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
      .then((token) => {
        const claims = decodeAccessToken(token);
        if (claims) {
          setUser({ id: claims.sub, role: claims.role });
        }
      })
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
    setUser(res.data.employee);
    return res.data.employee;
  }, []);

  const value = useMemo(() => ({ user, isLoading, login, logout }), [user, isLoading, login, logout]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return ctx;
}
