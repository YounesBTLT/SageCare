import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { authService } from "@/services/auth.service";
import { sessionStore } from "@/services/api-client";
import type { AuthUser, AuthUserRole, LoginRequest } from "@/types/auth";

interface AuthValue { user: AuthUser|null; isAuthenticated:boolean; isLoading:boolean; login:(credentials:LoginRequest, remember:boolean)=>Promise<AuthUser>; logout:()=>Promise<void>; refreshSession:()=>Promise<void>; updateCurrentUser:(user:AuthUser)=>void; hasRole:(...roles:AuthUserRole[])=>boolean; }
const AuthContext=createContext<AuthValue|null>(null);
export const homeByRole: Record<AuthUserRole,string>={client:"/client/dashboard",technician:"/technician/dashboard",admin:"/admin/dashboard"};

export function AuthProvider({children}:{children:ReactNode}) {
  const [user,setUser]=useState<AuthUser|null>(null); const [isLoading,setLoading]=useState(true);
  const refreshSession=useCallback(async()=>{ if (!sessionStore.accessToken() && !sessionStore.refreshToken()) { setUser(null); return; } try { setUser(await authService.currentUser()); } catch { sessionStore.clear(); setUser(null); } },[]);
  useEffect(()=>{ refreshSession().finally(()=>setLoading(false)); },[refreshSession]);
  const login=useCallback(async(credentials:LoginRequest,remember:boolean)=>{ const result=await authService.login(credentials); sessionStore.save(result,remember); try { const current=await authService.currentUser(); setUser(current); return current; } catch(error) { sessionStore.clear(); throw error; } },[]);
  const logout=useCallback(async()=>{ try { await authService.logout(); } catch { /* la déconnexion locale reste prioritaire */ } finally { sessionStore.clear(); setUser(null); } },[]);
  const updateCurrentUser=useCallback((current:AuthUser)=>setUser(previous=>previous?.public_id===current.public_id?current:previous),[]);
  const value=useMemo<AuthValue>(()=>({user,isAuthenticated:!!user,isLoading,login,logout,refreshSession,updateCurrentUser,hasRole:(...roles)=>!!user&&roles.includes(user.role)}),[user,isLoading,login,logout,refreshSession,updateCurrentUser]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
export function useAuth(){const value=useContext(AuthContext);if(!value)throw new Error("useAuth doit être utilisé dans AuthProvider");return value;}
