import { ChevronLeft, TicketX } from "lucide-react";
import { Link } from "react-router";

export function TicketNotFoundState() {
  return (
    <div className="p-6 flex min-h-[60vh] items-center justify-center text-center">
      <div className="max-w-sm">
        <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-2xl bg-slate-100">
          <TicketX size={30} className="text-slate-400" />
        </div>
        <h1 className="mb-2 text-xl font-bold text-slate-800">Ticket introuvable</h1>
        <p className="mb-6 text-sm text-slate-500">Ce ticket n’existe pas ou n’est plus disponible.</p>
        <Link to="/client/tickets" className="inline-flex items-center gap-1.5 rounded-xl bg-[#1B4F8A] px-5 py-2.5 text-xs font-semibold text-white hover:bg-[#163f70] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500 focus-visible:ring-offset-2">
          <ChevronLeft size={14} /> Retour à mes tickets
        </Link>
      </div>
    </div>
  );
}
