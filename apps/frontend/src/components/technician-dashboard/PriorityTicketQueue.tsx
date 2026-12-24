import { TicketState, Urgency } from "../common/Design";
import { Link } from "react-router";
import type { TicketListItem } from "@/types/ticket";
export function PriorityTicketQueue({
  tickets,
}: {
  tickets: TicketListItem[];
}) {
  return (
    <section className="xl:col-span-2">
      <div className="flex justify-between mb-4">
        <h2 className="text-sm font-semibold">Tickets affectés récents</h2>
        <Link
          to="/technician/tickets/assigned"
          className="text-xs text-[#1B4F8A]"
        >
          Voir tous
        </Link>
      </div>
      <div className="bg-white rounded-2xl border overflow-hidden">
        {!tickets.length ? (
          <p className="text-sm text-slate-500 text-center py-12">
            Aucun ticket ne vous est actuellement affecté.
          </p>
        ) : (
          tickets.map((t) => (
            <div
              key={t.public_id}
              className={`flex flex-wrap items-center gap-4 px-5 py-4 border-b ${t.priority === "critical" ? "border-l-2 border-l-red-400" : ""}`}
            >
              <div className="flex-1 min-w-[150px] break-words">
                <div className="flex flex-wrap gap-2 text-[11px]">
                  <span>
                    <Urgency priority={t.priority} />
                  </span>
                  <span>
                    <TicketState status={t.status} />
                  </span>
                </div>
                <div className="text-xs font-medium">{t.title}</div>
                <div className="text-[11px] text-slate-400">
                  {t.client.first_name} {t.client.last_name} ·{" "}
                  {t.product || "Produit non renseigné"}
                </div>
              </div>
              <div className="text-[11px] text-slate-400">
                {new Date(t.updated_at).toLocaleDateString("fr-FR")}
              </div>
              <Link
                to={`/technician/tickets/${t.public_id}`}
                className="text-xs text-[#1B4F8A]"
              >
                Ouvrir
              </Link>
            </div>
          ))
        )}
      </div>
    </section>
  );
}
