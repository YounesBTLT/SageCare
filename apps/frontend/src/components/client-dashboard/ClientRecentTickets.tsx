import { TicketState, Urgency } from "../common/Design";
import { ChevronRight, Eye } from "lucide-react";
import { Link } from "react-router";
import type { TicketListItem } from "@/types/ticket";
export function ClientRecentTickets({
  tickets,
}: {
  tickets: TicketListItem[];
}) {
  return (
    <section>
      <div className="flex justify-between mb-4">
        <h2 className="text-sm font-semibold">Tickets récents</h2>
        <Link
          to="/client/tickets"
          className="text-xs text-[#1B4F8A] flex gap-1"
        >
          Voir tous <ChevronRight size={12} />
        </Link>
      </div>
      {!tickets.length ? (
        <div className="bg-white border rounded-2xl p-8 text-center text-sm text-slate-500">
          Aucune demande récente.
        </div>
      ) : (
        <div className="bg-white border rounded-2xl overflow-x-auto">
          <table className="w-full sc-records min-w-[600px] text-xs">
            <thead className="bg-slate-50">
              <tr>
                {[
                  "Référence",
                  "Sujet",
                  "Priorité",
                  "Statut",
                  "Mise à jour",
                  "",
                ].map((h) => (
                  <th key={h} className="text-left px-5 py-3">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {tickets.map((t) => (
                <tr key={t.public_id} className="border-t">
                  <td className="px-5 py-3 font-mono">{t.reference}</td>
                  <td className="px-5 py-3">
                    <b>{t.title}</b>
                    <div className="text-slate-400">
                      {t.product || "Produit non renseigné"}
                    </div>
                  </td>
                  <td className="px-5 py-3">
                    <Urgency priority={t.priority} />
                  </td>
                  <td className="px-5 py-3">
                    <TicketState status={t.status} />
                  </td>
                  <td className="px-5 py-3">
                    {new Date(t.updated_at).toLocaleDateString("fr-FR")}
                  </td>
                  <td className="px-5 py-3">
                    <Link
                      to={`/client/tickets/${t.public_id}`}
                      className="text-[#1B4F8A] flex gap-1"
                    >
                      <Eye size={12} />
                      Voir
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
