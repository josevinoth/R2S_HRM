import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import api from "../services/api";
import { TenantInfo, UserProfile } from "../types";

interface AuthContextValue {
  user: UserProfile | null;
  tenant: TenantInfo | null;
  roles: string[];
  permissions: string[];
  enabledModules: string[];
  loading: boolean;
  login: (email: string, password: string) => Promise<{ user: UserProfile }>;
  logout: () => Promise<void>;
  refreshProfile: () => Promise<void>;
  hasPermission: (perm: string) => boolean;
  hasModule: (moduleCode?: string) => boolean;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [tenant, setTenant] = useState<TenantInfo | null>(null);
  const [roles, setRoles] = useState<string[]>([]);
  const [permissions, setPermissions] = useState<string[]>([]);
  const [enabledModules, setEnabledModules] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);

  const refreshProfile = useCallback(async () => {
    const token = localStorage.getItem("r2s_access_token");
    if (!token) {
      setUser(null);
      setTenant(null);
      setLoading(false);
      return;
    }
    try {
      const res = await api.get("/auth/me/");
      setUser(res.data.user);
      setTenant(res.data.tenant);
      setRoles(res.data.roles || []);
      setPermissions(res.data.permissions || []);
      setEnabledModules(res.data.enabled_modules || []);
    } catch {
      localStorage.removeItem("r2s_access_token");
      localStorage.removeItem("r2s_refresh_token");
      setUser(null);
      setTenant(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshProfile();
  }, [refreshProfile]);

  const login = async (email: string, password: string) => {
    const res = await api.post("/auth/login/", { email, password });
    localStorage.setItem("r2s_access_token", res.data.access);
    localStorage.setItem("r2s_refresh_token", res.data.refresh);
    setUser(res.data.user);
    setTenant(res.data.tenant);
    setRoles(res.data.roles || []);
    setPermissions(res.data.permissions || []);
    setEnabledModules(res.data.enabled_modules || []);
    return { user: res.data.user };
  };

  const logout = async () => {
    const refresh = localStorage.getItem("r2s_refresh_token");
    try {
      if (refresh) {
        await api.post("/auth/logout/", { refresh });
      }
    } catch {
      // Ignore logout network errors
    } finally {
      localStorage.removeItem("r2s_access_token");
      localStorage.removeItem("r2s_refresh_token");
      setUser(null);
      setTenant(null);
      setRoles([]);
      setPermissions([]);
      setEnabledModules([]);
    }
  };

  const hasPermission = (perm: string) => {
    if (user?.is_super_admin) return true;
    return permissions.includes(perm);
  };

  const hasModule = (moduleCode?: string) => {
    if (!moduleCode) return true;
    if (user?.is_super_admin) return true;
    return enabledModules.includes(moduleCode);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        tenant,
        roles,
        permissions,
        enabledModules,
        loading,
        login,
        logout,
        refreshProfile,
        hasPermission,
        hasModule,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
};
