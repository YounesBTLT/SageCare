import { Search, X } from "lucide-react";
import { FilterBar } from "@/components/common/FilterBar";
import type { TicketPriority, TicketStatus } from "@/types/ticket";

interface ClientTicketFiltersProps {
  search: string;
  status: TicketStatus | "all";
  priority: TicketPriority | "all";
  onSearchChange: (value: string) => void;
  onStatusChange: (value: TicketStatus | "all") => void;
  onPriorityChange: (value: TicketPriority | "all") => void;
  onReset: () => void;
}

export function ClientTicketFilters({
  search,
  status,
  priority,
  onSearchChange,
  onStatusChange,
  onPriorityChange,
  onReset,
}: ClientTicketFiltersProps) {
  const hasActiveFilters = search !== "" || status !== "all" || priority !== "all";

  return (
    <FilterBar>
      <div className="relative flex-1 min-w-44">
        <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
        <input
          type="text"
          value={search}
          onChange={(event) => onSearchChange(event.target.value)}
          placeholder="Rechercher par titre ou ID…"
          className="w-full pl-8 pr-4 py-2.5 text-xs border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-[#1B4F8A]/20 focus:border-[#1B4F8A] bg-slate-50 placeholder:text-slate-400"
        />
      </div>
      <select value={status} onChange={(event) => onStatusChange(event.target.value as TicketStatus | "all")} className="px-3 py-2.5 text-xs border border-slate-200 rounded-xl bg-slate-50 focus:outline-none text-slate-700">
        <option value="all">Tous les statuts</option>
        <option value="nouveau">Nouveau</option>
        <option value="en_cours">En cours</option>
        <option value="en_attente">En attente</option>
        <option value="résolu">Résolu</option>
        <option value="fermé">Fermé</option>
      </select>
      <select value={priority} onChange={(event) => onPriorityChange(event.target.value as TicketPriority | "all")} className="px-3 py-2.5 text-xs border border-slate-200 rounded-xl bg-slate-50 focus:outline-none text-slate-700">
        <option value="all">Toutes priorités</option>
        <option value="critique">Critique</option>
        <option value="haute">Haute</option>
        <option value="moyenne">Moyenne</option>
        <option value="basse">Basse</option>
      </select>
      {hasActiveFilters && (
        <button type="button" onClick={onReset} className="text-xs text-slate-400 hover:text-red-500 flex items-center gap-1 px-2 py-1 rounded-lg hover:bg-red-50 transition-colors">
          <X size={12} /> Réinitialiser
        </button>
      )}
    </FilterBar>
  );
}
