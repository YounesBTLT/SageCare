import { ChevronLeft, Power } from "lucide-react";
import { Link } from "react-router";
import { Avatar } from "@/components/common/Avatar";
import type { UserDetail, UserRole } from "@/types/user";
const labels: Record<UserRole, string> = {
  client: "Client",
  technician: "Technicien",
  admin: "Administrateur",
};
export function AdminUserProfileCard({
  user,
  ticketCount,
  onToggle,
  busy,
}: {
  user: UserDetail;
  ticketCount?: number;
  onToggle: () => void;
  busy: boolean;
}) {
  const name = `${user.first_name} ${user.last_name}`;
  return (
    <>
      <Link to="/admin/users" className="inline-flex gap-1 text-xs">
        <ChevronLeft size={14} />
        Retour aux utilisateurs
      </Link>
      <section className="bg-white rounded-2xl border p-5">
        <div className="flex justify-between flex-wrap gap-3">
          <div className="flex gap-4 min-w-0 [overflow-wrap:anywhere]">
            <Avatar name={name} shape="rounded-full" className="w-12 h-12" />
            <div>
              <h1 className="text-xl font-bold">{name}</h1>
              <p className="text-xs text-slate-500">{user.email}</p>
            </div>
          </div>
          <button
            disabled={busy}
            onClick={onToggle}
            className={`border px-4 py-2 rounded-xl text-xs flex gap-1 ${user.is_active ? "text-red-600" : "text-green-600"}`}
          >
            <Power size={13} />
            {user.is_active ? "Désactiver" : "Activer"}
          </button>
        </div>
        <dl className="grid grid-cols-2 lg:grid-cols-4 gap-4 mt-6 pt-5 border-t">
          {[
            ["Rôle", labels[user.role]],
            ["Statut", user.is_active ? "Actif" : "Désactivé"],
            ["Vérifié", user.is_verified ? "Oui" : "Non"],
            ["Créé le", new Date(user.created_at).toLocaleDateString("fr-FR")],
            [
              "Dernière connexion",
              user.last_login_at
                ? new Date(user.last_login_at).toLocaleString("fr-FR")
                : "Jamais",
            ],
            [
              user.role === "admin" ? "Tous les tickets" : "Tickets associés",
              ticketCount === undefined ? "Indisponible" : String(ticketCount),
            ],
          ].map(([l, v]) => (
            <div key={l}>
              <dt className="text-[11px] text-slate-400">{l}</dt>
              <dd className="text-xs font-semibold mt-1">{v}</dd>
            </div>
          ))}
        </dl>
      </section>
    </>
  );
}
