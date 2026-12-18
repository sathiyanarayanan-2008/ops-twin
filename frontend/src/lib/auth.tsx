"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { apiFetch, getStoredToken, Project, setStoredToken, User } from "@/lib/api";

interface AuthContextValue {
  user: User | null;
  projects: Project[];
  activeProject: Project | null;
  setActiveProjectId: (id: number) => void;
  loading: boolean;
  loginWithToken: (token: string, user: User) => Promise<void>;
  logout: () => void;
  refreshWorkspace: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [projects, setProjects] = useState<Project[]>([]);
  const [activeProjectId, setActiveProjectIdState] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);

  const loadWorkspace = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      setUser(null);
      setProjects([]);
      setLoading(false);
      return;
    }
    try {
      const [me, projList] = await Promise.all([
        apiFetch<User>("/api/v1/auth/me"),
        apiFetch<Project[]>("/api/v1/projects"),
      ]);
      setUser(me);
      setProjects(projList);
      const savedProj = localStorage.getItem("opstwin_project_id");
      const savedId = savedProj ? Number(savedProj) : null;
      if (savedId && projList.some((p) => p.id === savedId)) {
        setActiveProjectIdState(savedId);
      } else if (projList.length > 0) {
        setActiveProjectIdState(projList[0].id);
      }
    } catch {
      setStoredToken(null);
      setUser(null);
      setProjects([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadWorkspace();
  }, [loadWorkspace]);

  const loginWithToken = async (token: string, loggedUser: User) => {
    setStoredToken(token);
    setUser(loggedUser);
    setLoading(true);
    await loadWorkspace();
  };

  const logout = () => {
    setStoredToken(null);
    localStorage.removeItem("opstwin_project_id");
    setUser(null);
    setProjects([]);
    setActiveProjectIdState(null);
  };

  const setActiveProjectId = (id: number) => {
    setActiveProjectIdState(id);
    localStorage.setItem("opstwin_project_id", String(id));
  };

  const activeProject = projects.find((p) => p.id === activeProjectId) || projects[0] || null;

  return (
    <AuthContext.Provider
      value={{
        user,
        projects,
        activeProject,
        setActiveProjectId,
        loading,
        loginWithToken,
        logout,
        refreshWorkspace: loadWorkspace,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
