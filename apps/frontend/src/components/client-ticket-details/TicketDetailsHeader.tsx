import { Calendar, ChevronLeft, Layers, RefreshCw, Star, Tag } from "lucide-react";
import { Link } from "react-router";
import { PriorityBadge } from "@/components/tickets/PriorityBadge";
import { StatusBadge } from "@/components/tickets/StatusBadge";
import type { Ticket } from "@/types/ticket";

export function TicketDetailsHeader({ ticket }: { ticket: Ticket }) {
  return (
    <>
      <Link to="/client/tickets" className="flex items-center gap-1.5 text-xs text-slate-500 hover:text-slate-700 mb-5 transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500 rounded-lg w-fit">
        <ChevronLeft size={14} /> Retour aux tickets
      </Link>

      <header className="bg-white rounded-2xl border border-slate-200 p-5 mb-5">
        <div className="flex items-start justify-between gap-4 mb-3">
          <div>
            <div className="flex items-center gap-2 flex-wrap mb-2">
              <span className="font-mono text-[11px] text-slate-400">{ticket.id}</span>
              <PriorityBadge priority={ticket.priority} />
              <StatusBadge status={ticket.status} />
            </div>
            <h1 className="text-lg font-bold text-slate-800">{ticket.title}</h1>
          </div>
        </div>
        <div className="flex flex-wrap gap-4 text-xs text-slate-500">
          <span className="flex items-center gap-1.5"><Tag size={12} />{ticket.product}</span>
          <span className="flex items-center gap-1.5"><Layers size={12} />{ticket.category}</span>
          <span className="flex items-center gap-1.5"><Calendar size={12} />Créé le {ticket.created}</span>
          <span className="flex items-center gap-1.5"><RefreshCw size={12} />Mis à jour le {ticket.updated}</span>
          {ticket.tech && <span className="flex items-center gap-1.5"><Star size={12} />Technicien : {ticket.tech}</span>}
        </div>
      </header>
    </>
  );
}
