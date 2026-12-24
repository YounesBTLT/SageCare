import { Link } from "react-router";
import { TicketState, Urgency } from "@/components/common/Design";
import type { TicketListItem } from "@/types/ticket";
export function AdminUserTickets({
  tickets,
  all = false,
}: {
  tickets: TicketListItem[];
  all?: boolean;
}) {
  return (
    <section className="bg-white rounded-2xl border p-5">
      <h2 className="text-sm font-semibold mb-4">
        {all ? "Tous les tickets" : "Tickets associés"}
      </h2>
      {!tickets.length ? (
        <p className="text-sm text-slate-500 text-center py-6">
          {all ? "Aucun ticket" : "Aucun ticket associé"}
        </p>
      ) : (
        <div className="space-y-2">
          {tickets.map((t) => (
            <div
              key={t.public_id}
              className="flex flex-wrap items-center gap-3 border rounded-xl p-3"
            >
              <div className="flex-auto basis-52 min-w-0 [overflow-wrap:anywhere]">
                <b className="text-xs">{t.title}</b>
                <p className="text-[11px] text-slate-400">
                  {t.reference} · {t.product || "Produit non renseigné"}
                </p>
              </div>
              <Urgency priority={t.priority} />
              <TicketState status={t.status} />
              <Link
                aria-label={`Voir le ticket ${t.reference}`}
                to={`/admin/tickets/${t.public_id}`}
                className="text-xs text-[#1B4F8A]"
              >
                Voir
              </Link>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
