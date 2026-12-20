import { ArrowDown, ArrowRight, ArrowUp, Zap, type LucideIcon } from "lucide-react";
import type { TicketPriority } from "@/types/ticket";

const styles: Record<TicketPriority, { label: string; className: string; icon: LucideIcon }> = {
  basse: { label: "Basse", className: "bg-slate-50 text-slate-600 border-slate-200", icon: ArrowDown },
  moyenne: { label: "Moyenne", className: "bg-amber-50 text-amber-700 border-amber-200", icon: ArrowRight },
  haute: { label: "Haute", className: "bg-orange-50 text-orange-700 border-orange-200", icon: ArrowUp },
  critique: { label: "Critique", className: "bg-red-50 text-red-700 border-red-200", icon: Zap },
};

export function PriorityBadge({ priority }: { priority: TicketPriority }) {
  const config = styles[priority];
  const Icon = config.icon;
  return (
    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full border text-xs font-medium ${config.className}`}>
      <Icon size={10} />
      {config.label}
    </span>
  );
}
