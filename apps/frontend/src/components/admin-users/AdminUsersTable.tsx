import { Eye, Power } from "lucide-react";
import { Link } from "react-router";
import { Avatar } from "@/components/common/Avatar";
import { EDITABLE_USER_ROLES, USER_ROLE_LABELS } from "@/constants/userRoles";
import type { EditableUserRole, UserListItem, UserRole } from "@/types/user";

const styles: Record<UserRole, string> = {
  client: "bg-blue-50 text-blue-700",
  technician: "bg-violet-50 text-violet-700",
  admin: "bg-emerald-50 text-emerald-700",
};

interface Props {
  users: UserListItem[];
  busy: string | null;
  onToggle: (user: UserListItem) => void;
  onRole: (user: UserListItem, role: EditableUserRole) => void;
}

export function AdminUsersTable({ users, busy, onToggle, onRole }: Props) {
  return (
    <div className="bg-white rounded-2xl border overflow-x-auto">
      <table className="w-full sc-records sc-users min-w-[760px] text-xs">
        <thead className="bg-slate-50">
          <tr>
            {[
              "Utilisateur",
              "Rôle",
              "Statut",
              "Vérifié",
              "Créé le",
              "Dernière connexion",
              "Actions",
            ].map((heading) => (
              <th key={heading} className="text-left px-5 py-3 text-slate-500">
                {heading}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {users.map((user) => {
            const name = `${user.first_name} ${user.last_name}`;
            return (
              <tr key={user.public_id} className="border-t hover:bg-slate-50">
                <td className="px-5 py-3">
                  <div className="flex gap-3 items-center">
                    <Avatar
                      name={name}
                      shape="rounded-full"
                      className="w-8 h-8 text-xs"
                    />
                    <div>
                      <b>{name}</b>
                      <div className="text-slate-400">{user.email}</div>
                    </div>
                  </div>
                </td>
                <td className="px-5 py-3">
                  {user.role === "client" ? (
                    <span
                      className={`inline-block rounded-lg border p-1 ${styles.client}`}
                    >
                      Client
                    </span>
                  ) : (
                    <select
                      aria-label={`Modifier le rôle de ${name}`}
                      value={user.role}
                      disabled={busy === user.public_id}
                      onChange={(event) =>
                        onRole(user, event.target.value as EditableUserRole)
                      }
                      className={`rounded-lg border p-1 ${styles[user.role]}`}
                    >
                      {EDITABLE_USER_ROLES.map((role) => (
                        <option key={role} value={role}>
                          {USER_ROLE_LABELS[role]}
                        </option>
                      ))}
                    </select>
                  )}
                </td>
                <td className="px-5 py-3">
                  <span
                    className={
                      user.is_active ? "text-green-600" : "text-slate-400"
                    }
                  >
                    {user.is_active ? "Actif" : "Désactivé"}
                  </span>
                </td>
                <td className="px-5 py-3">
                  {user.is_verified ? "Oui" : "Non"}
                </td>
                <td className="px-5 py-3">
                  {new Date(user.created_at).toLocaleDateString("fr-FR")}
                </td>
                <td className="px-5 py-3">
                  {user.last_login_at
                    ? new Date(user.last_login_at).toLocaleString("fr-FR")
                    : "Jamais"}
                </td>
                <td className="px-5 py-3">
                  <div className="flex gap-3">
                    <Link
                      aria-label={`Consulter ${name}`}
                      to={`/admin/users/${user.public_id}`}
                    >
                      <Eye size={14} />
                    </Link>
                    <button
                      aria-label={`${user.is_active ? "Désactiver" : "Activer"} ${name}`}
                      disabled={busy === user.public_id}
                      onClick={() => onToggle(user)}
                      className={
                        user.is_active ? "text-red-500" : "text-green-600"
                      }
                    >
                      <Power size={14} />
                    </button>
                  </div>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
