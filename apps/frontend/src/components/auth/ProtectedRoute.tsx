import type { ReactNode } from "react";
import { Navigate, useLocation } from "react-router";
import { LoadingState } from "@/components/common/LoadingState";
import { homeByRole, useAuth } from "@/features/auth/auth-context";
import type { AuthUserRole } from "@/types/auth";
export function ProtectedRoute({children,allowedRoles}:{children:ReactNode;allowedRoles:AuthUserRole[]}) {
  const {user,isLoading}=useAuth(); const location=useLocation();
  if(isLoading)return <LoadingState />;
  if(!user)return <Navigate to="/login" replace state={{from:location.pathname}} />;
  if(!allowedRoles.includes(user.role))return <Navigate to={homeByRole[user.role]} replace />;
  return <>{children}</>;
}
