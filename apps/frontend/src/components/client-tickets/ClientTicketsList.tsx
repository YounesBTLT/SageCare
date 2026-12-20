import { ChevronLeft, ChevronRight, Eye, Ticket as TicketIcon } from "lucide-react";
import { Link } from "react-router";
import { PriorityBadge } from "@/components/tickets/PriorityBadge";
import { StatusBadge } from "@/components/tickets/StatusBadge";
import { TicketTable } from "@/components/tickets/TicketTable";
import type { Ticket } from "@/types/ticket";

export function ClientTicketsList({ tickets }: { tickets: Ticket[] }) {
  return (
    <>
      <TicketTable>
        {tickets.length === 0 ? (
          <div className="py-16 flex flex-col items-center gap-3 text-center">
            <div className="w-12 h-12 bg-slate-100 rounded-2xl flex items-center justify-center">
              <TicketIcon size={22} className="text-slate-400" />
            </div>
            <div>
              <p className="text-sm font-medium text-slate-700">Aucun ticket trouvé</p>
              <p className="text-xs text-slate-400 mt-1">Modifiez vos filtres ou créez un nouveau ticket</p>
            </div>
          </div>
        ) : (
          <table className="w-full text-sm min-w-[700px]">
            <thead>
              <tr className="border-b border-slate-100 bg-slate-50">
                {["ID", "Sujet", "Produit", "Priorité", "Statut", "Créé le", "Mis à jour", ""].map((heading) => (
                  <th key={heading} className="text-left px-5 py-3 text-xs font-semibold text-slate-500 whitespace-nowrap">{heading}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {tickets.map((ticket) => (
                <tr key={ticket.id} className={`border-b border-slate-100 last:border-0 hover:bg-slate-50 transition-colors ${ticket.priority === "critique" ? "border-l-2 border-l-red-400" : ""}`}>
                  <td className="px-5 py-3.5"><span className="font-mono text-[11px] text-slate-400">{ticket.id}</span></td>
                  <td className="px-5 py-3.5 max-w-[180px]">
                    <div className="text-xs font-medium text-slate-800 truncate">{ticket.title}</div>
                    <div className="text-[11px] text-slate-400 mt-0.5">{ticket.category}</div>
                  </td>
                  <td className="px-5 py-3.5 text-xs text-slate-500 whitespace-nowrap">{ticket.product.replace("Sage ", "")}</td>
                  <td className="px-5 py-3.5"><PriorityBadge priority={ticket.priority} /></td>
                  <td className="px-5 py-3.5"><StatusBadge status={ticket.status} /></td>
                  <td className="px-5 py-3.5 text-xs text-slate-400 whitespace-nowrap">{ticket.created}</td>
                  <td className="px-5 py-3.5 text-xs text-slate-400 whitespace-nowrap">{ticket.updated}</td>
                  <td className="px-5 py-3.5">
                    <Link to={`/client/tickets/${ticket.id}`} className="text-xs text-[#1B4F8A] font-medium hover:underline flex items-center gap-1 whitespace-nowrap">
                      <Eye size={12} /> Voir
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </TicketTable>

      <div className="flex items-center justify-between">
        <span className="text-xs text-slate-500">{tickets.length} résultat{tickets.length > 1 ? "s" : ""}</span>
        <div className="flex items-center gap-1">
          <button type="button" className="px-3 py-1.5 text-xs border border-slate-200 rounded-lg text-slate-500 hover:bg-slate-50 flex items-center gap-1"><ChevronLeft size={12} /> Précédent</button>
          <button type="button" className="px-3 py-1.5 text-xs bg-[#1B4F8A] text-white rounded-lg font-medium">1</button>
          <button type="button" className="px-3 py-1.5 text-xs text-slate-500 rounded-lg hover:bg-slate-50">2</button>
          <button type="button" className="px-3 py-1.5 text-xs border border-slate-200 rounded-lg text-slate-500 hover:bg-slate-50 flex items-center gap-1">Suivant <ChevronRight size={12} /></button>
        </div>
      </div>
    </>
  );
}
