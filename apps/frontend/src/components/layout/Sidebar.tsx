import { Brand } from "@/components/common/Design";
import { ChevronLeft, ChevronRight, LogOut, X } from "lucide-react";
import { NavLink } from "react-router";
import { navigationByRole } from "./navigation";
import { Avatar } from "@/components/common/Avatar";
import { useAuth } from "@/features/auth/auth-context";
import type { UserRole } from "@/types/user";

const roleLabels: Record<UserRole, string> = {
  client: "Client",
  technician: "Technicien",
  admin: "Administrateur",
};

export function Sidebar({
  role,
  collapsed,
  mobile,
  onToggle,
  onClose,
}: {
  role: UserRole;
  collapsed: boolean;
  mobile?: boolean;
  onToggle: () => void;
  onClose?: () => void;
}) {
  const { user, logout } = useAuth();
  const name = user ? `${user.first_name} ${user.last_name}` : "Utilisateur";
  return (
    <aside
      aria-label={`Navigation ${roleLabels[role]}`}
      className={`sc-rail flex flex-col h-full flex-shrink-0 transition-all duration-200 ${mobile ? "w-[280px]" : collapsed ? "w-[76px]" : "w-[254px]"}`}
    >
      <div
        className={`flex items-center h-16 px-4 border-b border-white/10 ${collapsed && !mobile ? "justify-center" : "gap-2.5"}`}
      >
        <Brand compact={collapsed} />
        {(!collapsed || mobile) && (
          <>
            <span className="flex-1" />
            {mobile ? (
              <button
                type="button"
                onClick={onClose}
                aria-label="Fermer le menu"
                className="text-white/70 p-2"
              >
                <X size={18} />
              </button>
            ) : (
              <button
                type="button"
                onClick={onToggle}
                aria-label="Réduire la barre latérale"
                className="text-white/50 p-1"
              >
                <ChevronLeft size={14} />
              </button>
            )}
          </>
        )}
      </div>
      {collapsed && !mobile && (
        <button
          type="button"
          onClick={onToggle}
          aria-label="Déployer la barre latérale"
          className="mx-auto mt-3 text-white/50 p-2"
        >
          <ChevronRight size={14} />
        </button>
      )}
      <nav className="flex-1 px-2 py-3 space-y-0.5 overflow-y-auto">
        {!collapsed && (
          <p className="sc-nav-title">Espace {roleLabels[role]}</p>
        )}
        {navigationByRole[role].map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              aria-label={item.label}
              key={item.label}
              to={item.href}
              end={item.end}
              onClick={onClose}
              title={collapsed && !mobile ? item.label : undefined}
              className={({ isActive }) =>
                `w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-xs font-medium relative focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-300 ${isActive ? "bg-white/15 text-white" : "text-white/60 hover:bg-white/10 hover:text-white"} ${collapsed && !mobile ? "justify-center" : ""}`
              }
            >
              <Icon size={18} />
              {(!collapsed || mobile) && (
                <span className="flex-1 truncate">{item.label}</span>
              )}
              {item.badge && (!collapsed || mobile) && (
                <span className="bg-blue-500 text-white text-[10px] rounded-full px-1.5">
                  {item.badge}
                </span>
              )}
            </NavLink>
          );
        })}
      </nav>
      <div className="border-t border-white/10 p-3">
        {collapsed && !mobile ? (
          <button
            type="button"
            onClick={() => void logout()}
            aria-label="Se déconnecter"
            className="mx-auto block text-white/50 p-2"
          >
            <LogOut size={15} />
          </button>
        ) : (
          <div className="flex items-center gap-2">
            <Avatar name={name} />
            <div className="flex-1 min-w-0">
              <div className="text-white text-xs font-semibold truncate">
                {name}
              </div>
              <div className="text-[10px] text-blue-200">
                {roleLabels[role]}
              </div>
            </div>
            <button
              type="button"
              onClick={() => void logout()}
              aria-label="Se déconnecter"
              className="text-white/50 hover:text-red-400 p-2"
            >
              <LogOut size={15} />
            </button>
          </div>
        )}
      </div>
    </aside>
  );
}
