import { CheckCircle, Circle, Clock, RefreshCw, X, type LucideIcon } from "lucide-react";
import type { TicketStatus } from "@/types/ticket";

const styles: Record<TicketStatus, { label: string; className: string; icon: LucideIcon }> = {
  nouveau: { label: "Nouveau", className: "bg-blue-50 text-blue-700 border-blue-200", icon: Circle },
  en_cours: { label: "En cours", className: "bg-violet-50 text-violet-700 border-violet-200", icon: RefreshCw },
  en_attente: { label: "En attente", className: "bg-orange-50 text-orange-700 border-orange-200", icon: Clock },
  résolu: { label: "Résolu", className: "bg-green-50 text-green-700 border-green-200", icon: CheckCircle },
  fermé: { label: "Fermé", className: "bg-slate-100 text-slate-600 border-slate-200", icon: X },
};

export function StatusBadge({ status }: { status: TicketStatus }) {
  const config = styles[status];
  const Icon = config.icon;
  return (
    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full border text-xs font-medium ${config.className}`}>
      <Icon size={10} />
      {config.label}
    </span>
  );
}
