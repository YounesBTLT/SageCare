import type { ElementType } from "react";
import { Activity, BookOpen, Bot, CircleUserRound, Layers, LayoutDashboard, Plus, Settings, Ticket, Users } from "lucide-react";
import type { UserRole } from "@/types/user";

export interface NavigationItem { label: string; href: string; icon: ElementType; badge?: number; end?: boolean }
export const navigationByRole: Record<UserRole, NavigationItem[]> = {
  client: [
    { icon: LayoutDashboard, label: "Tableau de bord", href: "/client/dashboard" }, { icon: Ticket, label: "Mes tickets", href: "/client/tickets", end: true },
    { icon: Plus, label: "Nouveau ticket", href: "/client/tickets/new" }, { icon: Bot, label: "Assistant IA", href: "/client/chat" },
    { icon: CircleUserRound, label: "Mon profil", href: "/client/profile" },
  ],
  technician: [
    { icon: LayoutDashboard, label: "Tableau de bord", href: "/technician/dashboard" }, { icon: Ticket, label: "Mes tickets", href: "/technician/tickets/assigned" },
    { icon: Layers, label: "Tous les tickets", href: "/technician/tickets", end: true }, { icon: BookOpen, label: "Base de connaissances", href: "/technician/knowledge" },
    { icon: Bot, label: "Assistant IA", href: "/technician/chat" },
    { icon: CircleUserRound, label: "Mon profil", href: "/technician/profile" },
  ],
  admin: [
    { icon: LayoutDashboard, label: "Vue d'ensemble", href: "/admin/dashboard" }, { icon: Users, label: "Utilisateurs", href: "/admin/users" },
    { icon: Ticket, label: "Tous les tickets", href: "/admin/tickets" }, { icon: BookOpen, label: "Base de connaissances", href: "/admin/knowledge" },
    { icon: Activity, label: "Journaux", href: "/admin/logs" },
    { icon: Settings, label: "Paramètres", href: "/admin/settings" },
  ],
};
