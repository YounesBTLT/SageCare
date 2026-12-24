import {
  Legend,
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { AdminDashboardResponse } from "@/types/adminDashboard";
import { ticketStatusLabels } from "@/utils/ticketLabels";
const colors: Record<string, string> = {
  open: "var(--plot-blue)",
  in_progress: "var(--plot-violet)",
  waiting_client: "var(--plot-orange)",
  resolved: "var(--plot-green)",
  closed: "#75849b",
  cancelled: "var(--plot-red)",
};
const Title = ({ children }: { children: string }) => (
  <h2 className="text-sm font-semibold mb-4">{children}</h2>
);
export function AdminDashboardCharts({
  data,
}: {
  data: AdminDashboardResponse;
}) {
  const statuses = data.status_distribution.map((x) => ({
    ...x,
    label:
      ticketStatusLabels[x.name as keyof typeof ticketStatusLabels] || x.name,
    color: colors[x.name] ?? "#75849b",
  }));
  return (
    <div className="space-y-5">
      <div className="grid xl:grid-cols-3 gap-5">
        <section className="xl:col-span-2 bg-white rounded-2xl border p-5">
          <Title>Évolution des tickets</Title>
          {!data.ticket_trend.length ? (
            <p className="text-sm text-slate-500 py-20 text-center">
              Aucune donnée disponible pour cette période.
            </p>
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <AreaChart data={data.ticket_trend}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis
                  dataKey="date"
                  minTickGap={26}
                  tickFormatter={(v) =>
                    new Date(v).toLocaleDateString("fr-FR", {
                      day: "numeric",
                      month: "short",
                      timeZone: "UTC",
                    })
                  }
                  tick={{ fontSize: 12 }}
                />
                <YAxis />
                <Legend />
                <Tooltip />
                <Area
                  fillOpacity={0.12}
                  strokeWidth={2}
                  isAnimationActive={false}
                  dataKey="created"
                  name="Créés"
                  stroke="var(--plot-blue)"
                  fill="var(--plot-blue)"
                />
                <Area
                  fillOpacity={0.12}
                  strokeWidth={2}
                  isAnimationActive={false}
                  dataKey="resolved"
                  name="Résolus"
                  stroke="var(--plot-green)"
                  fill="var(--plot-green)"
                />
              </AreaChart>
            </ResponsiveContainer>
          )}
        </section>
        <section className="bg-white rounded-2xl border p-5">
          <Title>Répartition statuts</Title>
          {!statuses.length ? (
            <p className="text-sm text-slate-500">Aucune donnée.</p>
          ) : (
            <>
              <ResponsiveContainer width="100%" height={160}>
                <PieChart>
                  <Pie
                    nameKey="label"
                    stroke="var(--paper)"
                    isAnimationActive={false}
                    data={statuses}
                    dataKey="value"
                    innerRadius={42}
                    outerRadius={65}
                  >
                    {statuses.map((x) => (
                      <Cell key={x.name} fill={x.color} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
              {statuses.map((x) => (
                <div key={x.name} className="flex justify-between text-xs py-1">
                  <span>
                    <i
                      className="inline-block w-2 h-2 rounded-full mr-2"
                      style={{ background: x.color }}
                    />
                    {x.label}
                  </span>
                  <b>{x.value}</b>
                </div>
              ))}
            </>
          )}
        </section>
      </div>
      <section className="bg-white rounded-2xl border p-5">
        <Title>Charge des techniciens</Title>
        {!data.technician_workload.length ? (
          <p className="text-sm text-slate-500 py-12 text-center">
            Aucun technicien disponible.
          </p>
        ) : (
          <ResponsiveContainer
            width="100%"
            height={Math.max(210, data.technician_workload.length * 78 + 60)}
          >
            <BarChart data={data.technician_workload} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis type="number" />
              <YAxis
                type="category"
                dataKey="technician_name"
                width={100}
                tick={{ fontSize: 12 }}
              />
              <Legend />
              <Tooltip />
              <Bar
                isAnimationActive={false}
                dataKey="resolved_tickets"
                name="Résolus"
                radius={[0, 4, 4, 0]}
                fill="var(--plot-green)"
              />
              <Bar
                isAnimationActive={false}
                dataKey="in_progress_tickets"
                name="En cours"
                radius={[0, 4, 4, 0]}
                fill="var(--plot-violet)"
              />
              <Bar
                isAnimationActive={false}
                dataKey="critical_tickets"
                name="Critiques"
                radius={[0, 4, 4, 0]}
                fill="var(--plot-red)"
              />
            </BarChart>
          </ResponsiveContainer>
        )}
      </section>
    </div>
  );
}
