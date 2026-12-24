import { useEffect, useState } from "react";
import { userMessage } from "@/services/api-client";
import { userService } from "@/services/userService";
import type { TicketListItem } from "@/types/ticket";
import type { UserListItem } from "@/types/user";

interface Props {
  ticket: TicketListItem;
  busy: boolean;
  onAssign: (technicianPublicId: string) => Promise<void>;
}

export function AdminTicketAssignment({ ticket, busy, onAssign }: Props) {
  const [technicians, setTechnicians] = useState<UserListItem[]>([]);
  const [selected, setSelected] = useState(
    ticket.assigned_technician?.public_id ?? "",
  );
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(
    () => setSelected(ticket.assigned_technician?.public_id ?? ""),
    [ticket.assigned_technician?.public_id],
  );
  useEffect(() => {
    let active = true;
    (async () => {
      const all: UserListItem[] = [];
      for (let page = 1; active; page++) {
        const result = await userService.getTechnicians({
          page,
          page_size: 100,
        });
        all.push(...result.items);
        if (!result.total_pages || page >= result.total_pages) break;
      }
      return { items: all };
    })()
      .then((data) => {
        if (active)
          setTechnicians(
            data.items.filter(
              (user) => user.role === "technician" && user.is_active,
            ),
          );
      })
      .catch((reason) => {
        if (active) setError(userMessage(reason));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!selected || selected === ticket.assigned_technician?.public_id) return;
    setError("");
    setSuccess("");
    const wasAssigned = Boolean(ticket.assigned_technician);
    try {
      await onAssign(selected);
      setSuccess(
        wasAssigned
          ? "Ticket réaffecté avec succès."
          : "Ticket affecté avec succès.",
      );
    } catch (reason) {
      setError(userMessage(reason));
    }
  };

  return (
    <form onSubmit={submit} className="border-t pt-3 space-y-2">
      <p className="text-xs">
        <b>Technicien actuel :</b>{" "}
        {ticket.assigned_technician
          ? `${ticket.assigned_technician.first_name} ${ticket.assigned_technician.last_name}`
          : "Non affecté"}
      </p>
      {error && (
        <p role="alert" className="text-xs text-red-600">
          {error}
        </p>
      )}
      {success && (
        <p role="status" className="text-xs text-green-700">
          {success}
        </p>
      )}
      {!loading && !error && !technicians.length && (
        <p role="status">Aucun technicien actif disponible.</p>
      )}
      <div className="flex flex-wrap gap-2 items-center">
        <select
          aria-label="Technicien à affecter"
          disabled={loading || busy}
          value={selected}
          onChange={(event) => setSelected(event.target.value)}
          className="border rounded p-2 text-xs w-full min-w-0"
        >
          <option value="" disabled>
            {loading
              ? "Chargement des techniciens…"
              : "Choisir un technicien actif"}
          </option>
          {technicians.map((technician) => (
            <option key={technician.public_id} value={technician.public_id}>
              {technician.first_name} {technician.last_name} —{" "}
              {technician.email}
            </option>
          ))}
        </select>
        <button
          disabled={
            loading ||
            busy ||
            !selected ||
            selected === ticket.assigned_technician?.public_id
          }
          className="bg-[#1B4F8A] text-white px-4 py-2 rounded-xl text-xs disabled:opacity-50"
        >
          {busy
            ? "Enregistrement…"
            : ticket.assigned_technician
              ? "Réaffecter"
              : "Affecter"}
        </button>
      </div>
    </form>
  );
}
