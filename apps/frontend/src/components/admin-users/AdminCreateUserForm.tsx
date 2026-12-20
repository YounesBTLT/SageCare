import { useState } from "react";
import { CREATABLE_USER_ROLES, USER_ROLE_LABELS } from "@/constants/userRoles";
import { userMessage } from "@/services/api-client";
import { userService } from "@/services/userService";
import type { UserRole } from "@/types/user";

export function AdminCreateUserForm({
  onCreated,
  onCancel,
}: {
  onCreated: () => void;
  onCancel: () => void;
}) {
  const [form, setForm] = useState({
    first_name: "",
    last_name: "",
    email: "",
    role: "client" as UserRole,
    password: "",
  });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await userService.createUser(form);
      onCreated();
    } catch (reason) {
      setError(userMessage(reason));
    } finally {
      setBusy(false);
    }
  };

  return (
    <form onSubmit={submit} className="bg-white border rounded-2xl p-5 space-y-4">
      <h2 className="font-semibold">Ajouter un utilisateur</h2>
      {error && <p role="alert" className="text-xs text-red-600">{error}</p>}
      <div className="grid md:grid-cols-2 gap-3">
        {(["first_name", "last_name", "email", "password"] as const).map((key) => (
          <label key={key} className="text-xs">
            {{ first_name: "Prénom", last_name: "Nom", email: "Email", password: "Mot de passe temporaire" }[key]}
            <input
              required
              type={key === "password" ? "password" : key === "email" ? "email" : "text"}
              minLength={key === "password" ? 12 : 1}
              value={form[key]}
              onChange={(event) => setForm({ ...form, [key]: event.target.value })}
              className="mt-1 w-full border rounded-xl p-2.5"
            />
          </label>
        ))}
        <label className="text-xs">
          Rôle
          <select
            aria-label="Rôle du nouvel utilisateur"
            value={form.role}
            onChange={(event) => setForm({ ...form, role: event.target.value as UserRole })}
            className="mt-1 w-full border rounded-xl p-2.5"
          >
            {CREATABLE_USER_ROLES.map((role) => (
              <option key={role} value={role}>{USER_ROLE_LABELS[role]}</option>
            ))}
          </select>
        </label>
      </div>
      <div className="flex justify-end gap-2">
        <button type="button" onClick={onCancel} className="border rounded-xl px-4 py-2 text-xs">Annuler</button>
        <button disabled={busy} className="bg-[#1B4F8A] text-white rounded-xl px-4 py-2 text-xs">
          {busy ? "Création…" : "Créer"}
        </button>
      </div>
    </form>
  );
}
