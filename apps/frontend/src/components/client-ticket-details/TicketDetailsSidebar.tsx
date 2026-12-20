import { Activity } from "lucide-react";
import { PriorityBadge } from "@/components/tickets/PriorityBadge";
import { StatusBadge } from "@/components/tickets/StatusBadge";
import { Timeline } from "@/components/tickets/Timeline";
import type { Ticket, TicketHistoryItem } from "@/types/ticket";

export function TicketDetailsSidebar({ ticket, history }: { ticket: Ticket; history: TicketHistoryItem[] }) {
  return (
    <aside className="space-y-4">
      <section className="bg-white rounded-2xl border border-slate-200 p-5">
        <h2 className="text-xs font-semibold text-slate-600 uppercase tracking-wide mb-4">Informations</h2>
        <dl className="space-y-3">
          <div className="flex items-center justify-between"><dt className="text-[11px] text-slate-500">Statut</dt><dd><StatusBadge status={ticket.status} /></dd></div>
          <div className="flex items-center justify-between"><dt className="text-[11px] text-slate-500">Priorité</dt><dd><PriorityBadge priority={ticket.priority} /></dd></div>
          <div className="flex items-center justify-between"><dt className="text-[11px] text-slate-500">Produit</dt><dd className="text-[11px] text-slate-700 font-medium">{ticket.product}</dd></div>
          <div className="flex items-center justify-between"><dt className="text-[11px] text-slate-500">Catégorie</dt><dd className="text-[11px] text-slate-700 font-medium">{ticket.category}</dd></div>
          <div className="flex items-center justify-between"><dt className="text-[11px] text-slate-500">Technicien</dt><dd className="text-[11px] text-slate-700 font-medium">{ticket.tech ?? "—"}</dd></div>
        </dl>
      </section>

      <section className="bg-white rounded-2xl border border-slate-200 p-5">
        <h2 className="text-xs font-semibold text-slate-600 uppercase tracking-wide mb-4 flex items-center gap-2">
          <Activity size={12} className="text-slate-400" /> Historique
        </h2>
        <Timeline>
          {history.map((item) => (
            <div key={`${item.event}-${item.date}`} className="flex items-start gap-3.5 relative">
              <div className={`w-6 h-6 rounded-full ${item.color} flex items-center justify-center flex-shrink-0 z-10`}>
                <div className="w-1.5 h-1.5 bg-white rounded-full" />
              </div>
              <div>
                <div className="text-xs font-medium text-slate-700">{item.event}</div>
                <div className="text-[11px] text-slate-400 mt-0.5">{item.by} · {item.date}</div>
              </div>
            </div>
          ))}
        </Timeline>
      </section>
    </aside>
  );
}
