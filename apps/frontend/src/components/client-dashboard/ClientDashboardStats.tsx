import {
  CheckCircle,
  Clock,
  RefreshCw,
  Ticket,
  type LucideIcon,
} from "lucide-react";
export function ClientDashboardStats({
  data,
}: {
  data: { open: number; inProgress: number; waiting: number; resolved: number };
}) {
  const stats: {
    label: string;
    value: number;
    icon: LucideIcon;
    bg: string;
    fg: string;
  }[] = [
    {
      label: "Tickets ouverts",
      value: data.open,
      icon: Ticket,
      bg: "bg-blue-50",
      fg: "text-blue-600",
    },
    {
      label: "En cours",
      value: data.inProgress,
      icon: RefreshCw,
      bg: "bg-violet-50",
      fg: "text-violet-600",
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
    <div className="sc-kpis grid grid-cols-2 lg:grid-cols-4 gap-3.5">
      {stats.map(({ label, value, icon: Icon, bg, fg }) => (
        <div
          key={label}
          className="bg-white rounded-2xl border p-5 flex gap-3.5"
        >
          <div
            className={`w-10 h-10 ${bg} rounded-xl flex items-center justify-center`}
          >
            <Icon size={19} className={fg} />
          </div>
          <div>
            <div className="text-xs text-slate-500">{label}</div>
            <div className="text-2xl font-bold">{value}</div>
          </div>
        </div>
      ))}
    </div>
  );
}
