import type { ReactNode } from "react";
import { BrowserRouter } from "react-router";
import { AuthProvider } from "@/features/auth/auth-context";
import { NotificationProvider } from "@/features/notifications/notification-context";

export function AppProviders({ children }: { children: ReactNode }) {
  return <BrowserRouter><AuthProvider><NotificationProvider>{children}</NotificationProvider></AuthProvider></BrowserRouter>;
}
