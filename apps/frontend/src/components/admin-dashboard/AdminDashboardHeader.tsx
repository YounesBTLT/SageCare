import {
  AlertTriangle,
  CheckCircle,
  Circle,
  RefreshCw,
  Ticket,
  Users,
} from "lucide-react";
import type { AdminDashboardResponse } from "@/types/adminDashboard";
const periods = [
  { label: "7j", days: 7 },
  { label: "30j", days: 30 },
  { label: "90j", days: 90 },
  { label: "12m", days: 365 },
];
export function AdminDashboardHeader({
  days,
  onDaysChange,
  data,
  onRefresh,
}: {
  days: number;
  onDaysChange: (n: number) => void;
  data: AdminDashboardResponse;
  onRefresh: () => void;
}) {
  const k = data.kpis,
    cards = [
      ["Utilisateurs", k.total_users, Users],
      ["Total tickets", k.total_tickets, Ticket],
      ["Ouverts", k.open_tickets, Circle],
      ["En cours", k.in_progress_tickets, RefreshCw],
      ["Résolus", k.resolved_tickets, CheckCircle],
      ["Critiques", k.critical_tickets, AlertTriangle],
    ] as const;
  return (
    <>
      <div className="flex justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-xl font-bold">Vue d'ensemble</h1>
          <p className="text-xs text-slate-500">
            Mis à jour le {new Date(data.generated_at).toLocaleString("fr-FR")}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-1">
          {periods.map((p) => (
            <button
              key={p.days}
              aria-pressed={days === p.days}
              onClick={() => onDaysChange(p.days)}
              className={`text-xs px-3 py-1.5 rounded-xl ${days === p.days ? "bg-[#1B4F8A] text-white" : "border"}`}
            >
              {p.label}
            </button>
          ))}
          <button
            aria-label="Actualiser"
            onClick={onRefresh}
            className="border rounded-xl p-2"
          >
            <RefreshCw size={14} />
          </button>
        </div>
      </div>
      <div className="sc-kpis grid grid-cols-2 sm:grid-cols-3 xl:grid-cols-6 gap-3">
        {cards.map(([label, value, Icon]) => (
          <div key={label} className="bg-white rounded-xl border p-4">
            <Icon size={16} className="text-[#1B4F8A] mb-3" />
            <div className="text-2xl font-bold">{value}</div>
            <div className="text-[11px] text-slate-500">{label}</div>
          </div>
        ))}
      </div>
    </>
  );
}
