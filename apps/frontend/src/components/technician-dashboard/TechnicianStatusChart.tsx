import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
interface Point {
  name: string;
  value: number;
  color: string;
}
export function TechnicianStatusChart({ data }: { data: Point[] }) {
  return (
    <section>
      <h2 className="text-sm font-semibold mb-4">Répartition statuts</h2>
      <div className="bg-white rounded-2xl border p-5">
        {!data.length ? (
          <p className="text-sm text-slate-500 text-center py-16">
            Aucune donnée disponible.
          </p>
        ) : (
          <>
            <ResponsiveContainer width="100%" height={180}>
              <PieChart>
                <Pie
                  isAnimationActive={false}
                  stroke="var(--paper)"
                  data={data}
                  innerRadius={50}
                  outerRadius={72}
                  dataKey="value"
                >
                  {data.map((x) => (
                    <Cell key={x.name} fill={x.color} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
            {data.map((x) => (
              <div key={x.name} className="flex justify-between text-xs py-1">
                <span>
                  <i
                    className="inline-block w-2 h-2 rounded-full mr-2"
                    style={{ background: x.color }}
                  />
                  {x.name}
                </span>
                <b>{x.value}</b>
              </div>
            ))}
          </>
        )}
      </div>
    </section>
  );
}
