import { LoginView } from "@/components/auth/LoginView";
import { homeByRole, useAuth } from "@/features/auth/auth-context";
import { Navigate, useNavigate } from "react-router";
export function LoginPage() { const {login,user,isLoading}=useAuth(); const navigate=useNavigate(); if(!isLoading&&user)return <Navigate to={homeByRole[user.role]} replace />; return <LoginView onLogin={async(email,password,remember)=>{const current=await login({email,password},remember);navigate(homeByRole[current.role],{replace:true});}} />; }
