import { apiRequest, sessionStore } from "@/services/api-client";
import type { AuthUser, LoginRequest, LoginResponse, RefreshResponse } from "@/types/auth";
export const authService = {
  login: (credentials: LoginRequest) => apiRequest<LoginResponse>("/auth/login", { method: "POST", body: JSON.stringify(credentials) }, { public: true, retry401: false }),
  refresh: (refreshToken: string) => apiRequest<RefreshResponse>("/auth/refresh", { method: "POST", body: JSON.stringify({ refresh_token: refreshToken }) }, { public: true, retry401: false }),
  currentUser: () => apiRequest<AuthUser>("/users/me"),
  logout: async () => { const token=sessionStore.refreshToken(); if (token) await apiRequest<void>("/auth/logout", { method: "POST", body: JSON.stringify({ refresh_token: token }) }, { public: true, retry401: false }); },
  logoutAll: () => apiRequest<{status:string; revoked_sessions:number}>("/auth/logout-all", { method: "POST" }),
};
