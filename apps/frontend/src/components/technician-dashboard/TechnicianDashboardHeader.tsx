import {
  AlertTriangle,
  CheckCircle,
  Clock,
  RefreshCw,
  Ticket,
  Zap,
  type LucideIcon,
} from "lucide-react";
import { useAuth } from "@/features/auth/auth-context";
export function TechnicianDashboardHeader({
  data,
}: {
  data: {
    assigned: number;
    open: number;
    inProgress: number;
    waiting: number;
    critical: number;
    resolved: number;
  };
}) {
  const { user } = useAuth();
  const stats: {
    label: string;
    value: number;
    icon: LucideIcon;
    bg: string;
    fg: string;
  }[] = [
    {
      label: "Affectés",
      value: data.assigned,
      icon: Ticket,
      bg: "bg-blue-50",
      fg: "text-blue-600",
    },
    {
      label: "Ouverts",
      value: data.open,
      icon: Ticket,
      bg: "bg-sky-50",
      fg: "text-sky-600",
    },
    {
      label: "En cours",
      value: data.inProgress,
      icon: RefreshCw,
      bg: "bg-violet-50",
      fg: "text-violet-600",
    },
    {
      label: "Critiques",
      value: data.critical,
      icon: Zap,
      bg: "bg-red-50",
      fg: "text-red-600",
    },
    {
      label: "En attente",
      value: data.waiting,
      icon: Clock,
      bg: "bg-orange-50",
      fg: "text-orange-600",
    },
    {
      label: "Résolus",
      value: data.resolved,
      icon: CheckCircle,
      bg: "bg-green-50",
      fg: "text-green-600",
    },
  ];
  return (
    <>
      <div className="flex justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-xl font-bold">Tableau de bord — Technicien</h1>
          <p className="text-xs text-slate-500">
            {user ? `${user.first_name} ${user.last_name}` : "Technicien"} ·{" "}
            {new Date().toLocaleDateString("fr-FR", {
              weekday: "long",
              day: "numeric",
              month: "long",
              year: "numeric",
            })}
          </p>
        </div>
        {data.critical > 0 && (
          <div className="flex gap-2 bg-red-50 border border-red-200 text-red-700 text-xs px-3 py-2 rounded-xl">
            <AlertTriangle size={13} />
            {data.critical} ticket{data.critical > 1 ? "s" : ""} critique
            {data.critical > 1 ? "s" : ""} affecté{data.critical > 1 ? "s" : ""}
          </div>
        )}
      </div>
      <div className="sc-kpis grid grid-cols-2 sm:grid-cols-3 xl:grid-cols-6 gap-3">
        {stats.map(({ label, value, icon: Icon, bg, fg }) => (
          <div
            key={label}
            className="bg-white rounded-xl border p-4 text-center"
          >
            <div
              className={`w-9 h-9 ${bg} rounded-xl flex justify-center items-center mx-auto mb-2`}
            >
              <Icon size={17} className={fg} />
            </div>
            <div className="text-xl font-bold">{value}</div>
            <div className="text-[11px] text-slate-500">{label}</div>
          </div>
        ))}
      </div>
    </>
  );
}
