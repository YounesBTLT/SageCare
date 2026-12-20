import { useState } from "react";
import { Outlet } from "react-router";
import { Sidebar } from "@/components/layout/Sidebar";
import { Topbar } from "@/components/layout/Topbar";
import type { UserRole } from "@/types/user";

export function RoleLayout({ role }: { role: UserRole }) { const [collapsed, setCollapsed] = useState(false); const [mobileOpen, setMobileOpen] = useState(false); return <div className="flex h-dvh max-w-full bg-[#F4F6FA] overflow-hidden">
  <div className="hidden lg:block"><Sidebar role={role} collapsed={collapsed} onToggle={() => setCollapsed(value => !value)} /></div>
  {mobileOpen && <div className="fixed inset-0 z-50 lg:hidden"><button type="button" aria-label="Fermer le menu" className="absolute inset-0 bg-slate-950/45" onClick={() => setMobileOpen(false)} /><div className="relative h-full w-fit"><Sidebar role={role} collapsed={false} mobile onToggle={() => undefined} onClose={() => setMobileOpen(false)} /></div></div>}
  <div className="flex-1 flex flex-col min-w-0 overflow-hidden"><Topbar role={role} onOpenMenu={() => setMobileOpen(true)} /><main id="main-content" className="flex-1 min-w-0 overflow-y-auto overflow-x-hidden"><Outlet /></main></div>
</div>; }
