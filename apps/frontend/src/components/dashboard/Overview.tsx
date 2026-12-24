import { LoadingState } from "../common/LoadingState";
import { useState, useMemo, useRef, useEffect } from "react";
import {
  AreaChart,
  Area,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  CartesianGrid,
} from "recharts";
import {
  AlertTriangle,
  ArrowUpRight,
  CheckCircle2,
  CircleDot,
  Clock3,
  Inbox,
  Loader,
  RefreshCw,
  Users,
  X,
  Plus,
  BookOpen,
  Ticket,
  History,
  ChevronRight,
} from "lucide-react";
import type { TicketListItem } from "@/types/ticket";
import type { AdminDashboardResponse } from "@/types/adminDashboard";
import { TicketState, Urgency } from "../common/Design";
import { ClientQuickActions } from "../client-dashboard/ClientQuickActions";
import { useSnapshot } from "./useSnapshot";
import {
  duration,
  groupTickets,
  isActive,
  number,
  plots,
  trend,
  urgent,
  type Dimension,
  type Scope,
} from "./metrics";
import "./dashboard.css";

export type Counts = {
  total: number;
  open: number;
  progress: number;
  waiting: number;
  resolved: number;
  critical: number;
};
type Selection = { title: string; items: TicketListItem[] };
type Inspect = (selection: Selection) => void;
const plural = (n: number) => (n > 1 ? "tickets" : "ticket");
const timestamp = (iso: string) =>
  new Date(iso).toLocaleString("fr-FR", {
    dateStyle: "medium",
    timeStyle: "short",
  });
const periods = [
  [7, "7 j"],
  [30, "30 j"],
  [90, "90 j"],
  [365, "1 an"],
] as const;

function Evolution({
  admin,
  rows,
  at,
}: {
  admin?: AdminDashboardResponse;
  rows: TicketListItem[];
  at: string;
}) {
  const [days, setDays] = useState(365);
  const points = useMemo(
    () => trend(rows, admin?.ticket_trend, days, at),
    [rows, admin, days, at],
  );
  const series = [
    { key: "created", name: "Créés", color: "blue" },
    ...(admin
      ? [
          { key: "resolved", name: "Résolus", color: "green" },
          { key: "closed", name: "Fermés", color: "violet" },
        ]
      : []),
  ] as const;
  const totals = series.map((s) => ({
    ...s,
    total: points.reduce(
      (n, p) => n + Number(p[s.key as "created" | "resolved" | "closed"]),
      0,
    ),
  }));
  const [hidden, toggle] = useState<string[]>([]);
  return (
    <section className="db-panel db-evolution">
      <div className="db-line">
        <h2>Évolution des tickets</h2>
        <div className="db-tabs" aria-label="Période du graphique" role="group">
          {periods.map(([n, label]) => (
            <button
              key={n}
              aria-pressed={n === days}
              onClick={() => {
                setDays(n);
                toggle([]);
              }}
            >
              {label}
            </button>
          ))}
        </div>
      </div>
      <div className="db-legend">
        {totals.map((s) => (
          <button
            key={s.key}
            title={
              admin
                ? "Afficher ou masquer cette série"
                : "Tickets créés sur la période"
            }
            disabled={!admin}
            aria-pressed={!hidden.includes(s.key)}
            onClick={() =>
              toggle(
                hidden.includes(s.key)
                  ? hidden.filter((k) => k !== s.key)
                  : hidden.length === series.length - 1
                    ? []
                    : [...hidden, s.key],
              )
            }
          >
            <i style={{ background: "var(--plot-" + s.color + ")" }} />
            {s.name} <b>{number(s.total)}</b>
          </button>
        ))}
      </div>
      {!totals.some((x) => x.total) ? (
        <div className="db-quiet">
          Aucune donnée disponible pour cette période.
        </div>
      ) : (
        <>
          <ResponsiveContainer width="100%" height={224}>
            <AreaChart
              accessibilityLayer
              aria-label="Évolution des tickets. Utilisez les flèches gauche et droite pour parcourir les périodes."
              data={points}
              margin={{ top: 8, left: -20, right: 16, bottom: 0 }}
            >
              <CartesianGrid vertical={false} strokeDasharray="3 5" />
              <XAxis
                axisLine={false}
                tickLine={false}
                tickMargin={9}
                dataKey="label"
                minTickGap={20}
                tick={{ fontSize: 11 }}
              />
              <YAxis
                allowDecimals={false}
                axisLine={false}
                tickLine={false}
                tick={{ fontSize: 11 }}
              />
              <Tooltip
                isAnimationActive={false}
                contentStyle={{
                  background: "var(--paper)",
                  border: "1px solid var(--line)",
                  borderRadius: 12,
                  color: "var(--ink)",
                }}
                cursor={{ stroke: "var(--muted)" }}
              />
              {series.map((s) => (
                <Area
                  key={s.key}
                  type="linear"
                  hide={hidden.includes(s.key)}
                  isAnimationActive={false}
                  dataKey={s.key}
                  name={s.name}
                  stroke={"var(--plot-" + s.color + ")"}
                  strokeWidth={2.5}
                  fill={"var(--plot-" + s.color + ")"}
                  fillOpacity={0.08}
                  activeDot={{ r: 5, stroke: "var(--paper)", strokeWidth: 2 }}
                />
              ))}
            </AreaChart>
          </ResponsiveContainer>
          <details>
            <summary>
              Valeurs {days > 90 ? "mensuelles" : "quotidiennes"} · UTC
            </summary>
            <div className="db-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Période</th>
                    {series.map((s) => (
                      <th key={s.key}>{s.name}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {points.map((p) => (
                    <tr key={p.date}>
                      <td>{p.label}</td>
                      <td>{p.created}</td>
                      {admin && (
                        <>
                          <td>{p.resolved}</td>
                          <td>{p.closed}</td>
                        </>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
        </>
      )}
    </section>
  );
}

function Distribution({
  rows,
  inspect,
}: {
  rows: TicketListItem[];
  inspect: Inspect;
}) {
  const [by, set] = useState<Dimension>("status");
  const groups = groupTickets(rows, by);
  return (
    <section className="db-panel">
      <div className="db-line">
        <h2>Répartition</h2>
        <select
          aria-label="Répartir les tickets par"
          value={by}
          onChange={(e) => set(e.target.value as Dimension)}
        >
          <option value="status">Statut</option>
          <option value="priority">Priorité</option>
          <option value="category">Catégorie</option>
        </select>
      </div>
      {!rows.length ? (
        <p className="db-quiet">Aucun ticket à répartir.</p>
      ) : (
        <div className="db-groups">
          {groups.map(({ label, items, key }, i) => {
            const pct = (items.length / rows.length) * 100;
            const tone =
              by === "category"
                ? ["blue", "green", "violet", "orange"][i % 4]
                : plots[key];
            return (
              <button
                key={key}
                title={label + " · " + items.length + " / " + rows.length}
                onClick={() => inspect({ title: label, items })}
              >
                <span>
                  <strong>{label}</strong>
                  <b>{number(items.length)}</b>{" "}
                  <small>
                    {pct.toLocaleString("fr-FR", { maximumFractionDigits: 1 })}{" "}
                    %
                  </small>
                </span>
                <span className="db-track">
                  <i
                    style={{
                      width: pct + "%",
                      background: tone
                        ? "var(--plot-" + tone + ")"
                        : "var(--muted)",
                    }}
                  />
                </span>
              </button>
            );
          })}
        </div>
      )}
    </section>
  );
}

function TicketRows({ items, role }: { items: TicketListItem[]; role: Scope }) {
  return (
    <div className="db-items">
      {items.map((t) => (
        <a key={t.public_id} href={`/${role}/tickets/${t.public_id}`}>
          <div>
            <strong>{t.title}</strong>
            <small>
              {t.reference} ·{" "}
              <time dateTime={t.updated_at}>{timestamp(t.updated_at)}</time>
            </small>
          </div>
          <Urgency priority={t.priority} />
          <TicketState status={t.status} />
          <ChevronRight size={16} />
        </a>
      ))}
    </div>
  );
}
function Drilldown({
  selection,
  role,
  close,
}: {
  selection: Selection;
  role: Scope;
  close: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const [q, set] = useState("");
  useEffect(() => {
    ref.current?.showModal();
  }, []);
  const items = selection.items.filter((t) =>
    [t.title, t.reference, t.product, t.category]
      .join(" ")
      .toLowerCase()
      .includes(q.trim().toLowerCase()),
  );
  return (
    <dialog
      className="db-panel db-drill"
      ref={ref}
      aria-labelledby="drill-name"
      onCancel={close}
      onClick={(e) => {
        if (e.target === ref.current) close();
      }}
    >
      <div>
        <div className="db-line">
          <h2 id="drill-name">
            {selection.title} · {items.length}
          </h2>
          <button className="sc-icon" aria-label="Fermer" onClick={close}>
            <X size={18} />
          </button>
        </div>
        <input
          className="border"
          aria-label="Filtrer la sélection"
          placeholder="Référence, titre, catégorie ou produit"
          value={q}
          onChange={(e) => set(e.target.value)}
        />
        {items.length ? (
          <TicketRows role={role} items={items} />
        ) : (
          <p className="db-quiet">Aucun ticket correspondant.</p>
        )}
      </div>
    </dialog>
  );
}

function Workload({
  data,
  rows,
  inspect,
}: {
  data: AdminDashboardResponse;
  rows?: TicketListItem[];
  inspect: Inspect;
}) {
  const people = [...data.technician_workload].sort(
    (a, b) => b.active_tickets - a.active_tickets,
  );
  const peak = Math.max(1, ...people.map((p) => p.active_tickets));
  return (
    <section className="db-panel">
      <h2>Charge des techniciens</h2>
      <p className="db-muted">
        Les tickets en cours et les critiques peuvent faire partie des mêmes
        tickets actifs.
      </p>
      {!people.length ? (
        <p className="db-quiet">Aucun technicien disponible.</p>
      ) : (
        <div className="db-scroll">
          <table>
            <thead>
              <tr>
                <th>Technicien</th>
                <th>Actifs</th>
                <th>En cours</th>
                <th>Critiques actifs</th>
                <th>Résolus</th>
              </tr>
            </thead>
            <tbody>
              {people.map((p) => {
                const mine = rows?.filter(
                  (t) =>
                    t.assigned_technician?.public_id === p.technician_public_id,
                );
                function cell(
                  label: string,
                  n: number,
                  filter: (t: TicketListItem) => boolean,
                ) {
                  const items = mine?.filter(filter);
                  return (
                    <td>
                      <button
                        disabled={!items || items.length !== n}
                        aria-label={
                          p.technician_name + " · " + label + " · " + n
                        }
                        onClick={() =>
                          items &&
                          inspect({
                            title: p.technician_name + " · " + label,
                            items,
                          })
                        }
                      >
                        {number(n)}
                      </button>
                    </td>
                  );
                }
                return (
                  <tr key={p.technician_public_id}>
                    <td>
                      {p.technician_name}
                      {!p.is_active && " (inactif)"}
                      <span className="db-track">
                        <i
                          style={{
                            width: (100 * p.active_tickets) / peak + "%",
                            background: "var(--plot-blue)",
                          }}
                        />
                      </span>
                    </td>
                    {cell("Actifs", p.active_tickets, isActive)}
                    {cell(
                      "En cours",
                      p.in_progress_tickets,
                      (t) => t.status === "in_progress",
                    )}
                    {cell("Critiques actifs", p.critical_tickets, urgent)}
                    {cell(
                      "Résolus",
                      p.resolved_tickets,
                      (t) => t.status === "resolved",
                    )}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

type Props = {
  role: Scope;
  name?: string;
  counts: Counts;
  admin?: AdminDashboardResponse;
  at: string;
  refresh: () => void;
};
export function Overview({ role, name, counts: c, admin, at, refresh }: Props) {
  const [selection, inspect] = useState<Selection | null>(null);
  const snapshot = useSnapshot(role, at, c.total);
  const rows = c.total === 0 ? [] : snapshot.rows;
  const client = role === "client",
    tech = role === "technician";
  const base = "/" + role + "/tickets" + (tech ? "/assigned" : "");
  const active = c.open + c.progress + c.waiting;
  const metrics = [
    {
      label: tech ? "Total affectés" : "Total tickets",
      n: c.total,
      Icon: Inbox,
      url: "",
      tone: "blue",
    },
    {
      label: "Ouverts",
      n: c.open,
      Icon: CircleDot,
      url: "?status=open",
      tone: "blue",
    },
    {
      label: "En cours",
      n: c.progress,
      Icon: Loader,
      url: "?status=in_progress",
      tone: "violet",
    },
    {
      label: client ? "Votre réponse attendue" : "En attente client",
      n: c.waiting,
      Icon: Clock3,
      url: "?status=waiting_client",
      tone: "orange",
    },
    {
      label: "Résolus",
      n: c.resolved,
      Icon: CheckCircle2,
      url: "?status=resolved",
      tone: "green",
    },
    {
      label: "Critiques",
      n: c.critical,
      Icon: AlertTriangle,
      url: "?priority=critical",
      tone: "red",
    },
  ];
  const focus = rows
    ?.filter(client ? (t) => t.status === "waiting_client" : urgent)
    .sort(
      (a, b) =>
        +urgent(b) - +urgent(a) ||
        Date.parse(a.updated_at) - Date.parse(b.updated_at),
    );
  const focusTitle = client ? "À vous de répondre" : "Interventions urgentes";
  const waiting = rows?.filter((t) => !t.assigned_technician && isActive(t));
  const recent = tech ? "Tickets affectés récents" : "Activité récente";
  return (
    <div className="db p-6">
      <div className="db-line db-title">
        <div>
          <h1 className="text-xl font-bold">
            {client
              ? "Bonjour, " + name
              : tech
                ? "Mon tableau de bord"
                : "Vue d'ensemble"}
          </h1>
          <p className="db-muted">
            {client
              ? active
                ? `Vous avez ${active} ${plural(active)} actif${active > 1 ? "s" : ""}.`
                : "Vous n’avez actuellement aucun ticket actif."
              : tech
                ? name + " · Mes tickets affectés"
                : "Tous les tickets · Toutes périodes"}
          </p>
        </div>
        <div className="db-actions">
          <button
            title={"Actualisé le " + timestamp(at)}
            aria-label="Actualiser"
            onClick={refresh}
          >
            <RefreshCw size={16} />
          </button>
          {admin ? (
            <a href="/admin/users">
              <Users size={16} />
              {number(admin.kpis.total_users)} utilisateurs
            </a>
          ) : (
            <a href={tech ? "/technician/knowledge" : "/client/chat"}>
              <BookOpen size={16} />
              {tech ? "Base de connaissances" : "Assistant IA"}
            </a>
          )}
          <a
            className="db-main"
            href={
              client
                ? "/client/tickets/new"
                : role === "technician"
                  ? "/technician/tickets"
                  : base
            }
          >
            {client ? <Plus size={16} /> : <Ticket size={16} />}
            {client ? "Créer un ticket" : "Tous les tickets"}
          </a>
        </div>
      </div>
      <div className="db-kpis">
        {metrics.map(({ label, n, Icon, url, tone }) => (
          <a
            href={base + url}
            key={label}
            title={
              label +
              " · " +
              number(n) +
              (tone === "red" ? " · Tous statuts inclus" : "")
            }
          >
            <span style={{ color: "var(--plot-" + tone + ")" }}>
              <Icon size={18} />
            </span>
            <ArrowUpRight size={15} />
            <b>{number(n)}</b>
            <strong>{label}</strong>
          </a>
        ))}
      </div>
      {admin && (
        <div className="db-summary">
          <span title="Moyenne entre la création et la date de résolution enregistrée, tous tickets datés confondus">
            <Clock3 size={16} />
            Résolution moyenne{" "}
            <b>{duration(admin.kpis.average_resolution_time_hours)}</b>
          </span>
          <button
            disabled={!waiting}
            onClick={() =>
              waiting &&
              inspect({ title: "Actifs sans technicien", items: waiting })
            }
          >
            Actifs non affectés <b>{waiting?.length ?? "—"}</b>
            <ArrowUpRight size={14} />
          </button>
          <span title="Aucune échéance contractuelle fournie par le serveur">
            SLA · Objectifs non disponibles
          </span>
        </div>
      )}
      {!rows && (
        <section className="db-panel">
          <div className="db-line">
            <h2>
              <History size={17} />
              {recent}
            </h2>
            <a href={base}>
              Voir tous <ArrowUpRight size={14} />
            </a>
          </div>
          {snapshot.failed ? (
            <div className="db-panel db-line" role="alert">
              Détail incomplet. Les répartitions et listes concernées sont
              masquées.
              <button onClick={() => refresh()}>Réessayer</button>
            </div>
          ) : (
            !rows && <LoadingState label="Chargement des tickets…" />
          )}
        </section>
      )}
      <div className="db-split">
        {(admin || rows) && (
          <Evolution admin={admin} rows={rows ?? []} at={at} />
        )}
        {rows && <Distribution rows={rows} inspect={inspect} />}
      </div>
      {rows && focus && (
        <div className="db-split">
          <section className="db-panel">
            <div className="db-line">
              <h2>
                <History size={17} />
                {recent}
              </h2>
              <a href={base}>
                Voir tous <ArrowUpRight size={14} />
              </a>
            </div>
            <p className="db-muted">Dernières mises à jour des tickets</p>
            {rows.length ? (
              <TicketRows role={role} items={rows.slice(0, 5)} />
            ) : (
              <div className="db-quiet">Aucune activité à afficher.</div>
            )}
          </section>
          <section className="db-panel db-focus">
            <div className="db-line">
              <h2>
                <AlertTriangle size={17} />
                {focusTitle}
              </h2>
              <button
                aria-label={"Ouvrir la sélection · " + focusTitle}
                onClick={() => inspect({ title: focusTitle, items: focus })}
              >
                {focus.length} <ArrowUpRight size={14} />
              </button>
            </div>
            <p className="db-muted">
              {client
                ? "Tickets en attente de votre retour"
                : "Priorité critique · Ouverts, en cours ou en attente"}
            </p>
            {focus.length ? (
              <TicketRows role={role} items={focus.slice(0, 4)} />
            ) : (
              <div className="db-quiet">
                <CheckCircle2 size={24} />
                {client
                  ? "Aucune réponse attendue."
                  : "Aucun ticket critique actif."}
              </div>
            )}
          </section>
        </div>
      )}
      {admin && <Workload data={admin} rows={rows} inspect={inspect} />}
      {client && <ClientQuickActions />}
      <p className="db-muted">
        Actualisé le {timestamp(at)} · La période sélectionnée concerne
        uniquement le graphique d’évolution.
      </p>
      {selection && (
        <Drilldown
          role={role}
          selection={selection}
          close={() => inspect(null)}
        />
      )}
    </div>
  );
}
