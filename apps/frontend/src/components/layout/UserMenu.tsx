import { Link } from "react-router";
import { Avatar } from "@/components/common/Avatar";
import { useAuth } from "@/features/auth/auth-context";
import type { UserRole } from "@/types/user";
export function UserMenu({ role }: { role: UserRole }) {
  const { user } = useAuth();
  if (!user) return null;
  const name = `${user.first_name} ${user.last_name}`;
  return (
    <Link
      aria-label={`Profil de ${name}`}
      to={`/${role}/profile`}
      className="flex items-center gap-2 rounded-xl focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
    >
      <Avatar name={name} />
      <span className="hidden md:block">
        <span className="block text-xs font-semibold text-slate-700">
          {name}
        </span>
        <span className="block text-[11px] text-slate-500">
          {role === "technician"
            ? "Technicien"
            : role === "admin"
              ? "Administrateur"
              : "Client"}
        </span>
      </span>
    </Link>
  );
}
