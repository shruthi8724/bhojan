import React, { createContext, useContext, useEffect, useState } from "react";
import { apiRequest, getStoredToken } from "../api/client";
import type { AuthResponse, Household, User } from "../types";

interface AuthContextValue {
  user: User | null;
  households: Household[];
  activeHousehold: Household | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (payload: {
    email: string;
    password: string;
    full_name: string;
    household_name?: string;
    region: string;
    daily_budget_inr: number;
    default_servings: number;
  }) => Promise<void>;
  logout: () => void;
  refreshSession: () => Promise<void>;
  setActiveHouseholdId: (id: number) => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [households, setHouseholds] = useState<Household[]>([]);
  const [activeHouseholdId, setActiveHouseholdIdState] = useState<number | null>(() => {
    const saved = localStorage.getItem("bhojan_household_id");
    return saved ? Number(saved) : null;
  });
  const [loading, setLoading] = useState(true);

  const setActiveHouseholdId = (id: number) => {
    localStorage.setItem("bhojan_household_id", String(id));
    setActiveHouseholdIdState(id);
  };

  const refreshSession = async () => {
    const token = getStoredToken();
    if (!token) {
      setUser(null);
      setHouseholds([]);
      setLoading(false);
      return;
    }
    try {
      const [me, hhs] = await Promise.all([
        apiRequest<User>("/auth/me"),
        apiRequest<Household[]>("/households"),
      ]);
      setUser(me);
      setHouseholds(hhs);
      if (hhs.length > 0 && (!activeHouseholdId || !hhs.some((h) => h.id === activeHouseholdId))) {
        setActiveHouseholdId(hhs[0].id);
      }
    } catch {
      localStorage.removeItem("bhojan_token");
      localStorage.removeItem("bhojan_household_id");
      setUser(null);
      setHouseholds([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshSession();
  }, []);

  const handleAuthSuccess = async (res: AuthResponse) => {
    localStorage.setItem("bhojan_token", res.access_token);
    if (res.default_household_id) {
      setActiveHouseholdId(res.default_household_id);
    }
    await refreshSession();
  };

  const login = async (email: string, password: string) => {
    const res = await apiRequest<AuthResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    await handleAuthSuccess(res);
  };

  const register = async (payload: {
    email: string;
    password: string;
    full_name: string;
    household_name?: string;
    region: string;
    daily_budget_inr: number;
    default_servings: number;
  }) => {
    const res = await apiRequest<AuthResponse>("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    await handleAuthSuccess(res);
  };

  const logout = () => {
    localStorage.removeItem("bhojan_token");
    localStorage.removeItem("bhojan_household_id");
    setUser(null);
    setHouseholds([]);
    setActiveHouseholdIdState(null);
  };

  const activeHousehold =
    households.find((h) => h.id === activeHouseholdId) || households[0] || null;

  return (
    <AuthContext.Provider
      value={{
        user,
        households,
        activeHousehold,
        loading,
        login,
        register,
        logout,
        refreshSession,
        setActiveHouseholdId,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
