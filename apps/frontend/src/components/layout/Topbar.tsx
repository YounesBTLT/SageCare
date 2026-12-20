import { useState } from "react";
import { Bell, Menu, Search } from "lucide-react";
import { NotificationPanel } from "./NotificationPanel";
import { UserMenu } from "./UserMenu";
import type { UserRole } from "@/types/user";
import { useNotificationCount } from "@/features/notifications/notification-context";
export function Topbar({ role, onOpenMenu }: { role: UserRole; onOpenMenu: () => void }) { const [open, setOpen] = useState(false); const {unreadCount}=useNotificationCount(); return <header className="h-16 bg-white border-b border-slate-200 flex items-center px-3 sm:px-5 gap-2 sm:gap-4 flex-shrink-0 relative z-20">
  <button type="button" onClick={onOpenMenu} aria-label="Ouvrir le menu" className="lg:hidden p-2 rounded-xl text-slate-600 hover:bg-slate-100 focus-visible:ring-2 focus-visible:ring-blue-500"><Menu size={20} /></button>
  <div className="text-xs flex-1 min-w-0"><span className="text-slate-400">SageCare</span></div>
  <div className="relative hidden md:block"><Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" /><input aria-label="Recherche globale" placeholder="Rechercher…" className="pl-8 pr-4 py-2 text-xs border border-slate-200 rounded-xl bg-slate-50 focus:outline-none focus:ring-2 focus:ring-blue-500/30 w-52" /></div>
  <div className="relative"><button type="button" onClick={() => setOpen(value => !value)} aria-label="Afficher les notifications" aria-expanded={open} className="relative p-2 rounded-xl hover:bg-slate-100 text-slate-500 focus-visible:ring-2 focus-visible:ring-blue-500"><Bell size={19} />{unreadCount>0&&<span aria-label={`${unreadCount} notifications non lues`} className="absolute -top-1 -right-1 min-w-4 h-4 px-1 bg-blue-600 text-white text-[9px] rounded-full flex items-center justify-center">{unreadCount>99?"99+":unreadCount}</span>}</button>{open && <NotificationPanel onClose={() => setOpen(false)} />}</div><UserMenu role={role} />
</header>; }
