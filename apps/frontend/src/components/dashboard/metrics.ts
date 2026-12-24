import type { TicketListItem } from "@/types/ticket";
import type { TicketTrendPoint } from "@/types/adminDashboard";
import {
  getTicketPriorityLabel,
  getTicketStatusLabel,
} from "@/utils/ticketLabels";

export type Scope = "admin" | "client" | "technician";
export type Dimension = "status" | "priority" | "category";
export const isActive = (t: TicketListItem) =>
  ["open", "in_progress", "waiting_client"].includes(t.status);
export const urgent = (t: TicketListItem) =>
  isActive(t) && t.priority === "critical";
export const number = (n: number) => n.toLocaleString("fr-FR");
export function duration(hours: number | null) {
  if (hours == null || !Number.isFinite(hours) || hours < 0)
    return "Indisponible";
  const minutes = Math.round(hours * 60);
  if (minutes === 0 && hours > 0) return "< 1 min";
  if (minutes < 60) return minutes + " min";
  const h = Math.floor(minutes / 60);
  return (
    h + " h" + (minutes % 60 ? " " + String(minutes % 60).padStart(2, "0") : "")
  );
}
export const plots: Record<string, string> = {
  open: "blue",
  in_progress: "violet",
  waiting_client: "orange",
  resolved: "green",
  cancelled: "red",
  critical: "red",
  high: "orange",
  medium: "blue",
  low: "green",
};
export function groupTickets(rows: TicketListItem[], by: Dimension) {
  const groups = new Map<string, TicketListItem[]>();
  for (const t of rows) {
    const key = t[by]?.trim() || "";
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key)!.push(t);
  }
  return Array.from(groups, ([key, items]) => ({
    key,
    items,
    label:
      by === "category"
        ? key || "Sans catégorie"
        : by === "priority"
          ? getTicketPriorityLabel(key)
          : getTicketStatusLabel(key),
  })).sort(
    (a, b) =>
      b.items.length - a.items.length || a.label.localeCompare(b.label, "fr"),
  );
}

const day = 86400000;
const iso = (d: number) => new Date(d).toISOString().slice(0, 10);
const dateText = (date: string, monthly: boolean) =>
  new Date(date).toLocaleDateString("fr-FR", {
    month: "short",
    ...(monthly ? { year: "2-digit" } : { day: "numeric" }),
    timeZone: "UTC",
  });
// Les séries de l'API sont datées en UTC. N'inclure que les jours de la fenêtre demandée.
export function trend(
  rows: TicketListItem[],
  events: TicketTrendPoint[] | undefined,
  days: number,
  at: string,
) {
  const last = Date.parse(iso(Date.parse(at)));
  const first = last - (days - 1) * day;
  const bins = new Map<string, TicketTrendPoint>();
  const monthly = days > 90;
  const key = (date: string) => (monthly ? date.slice(0, 7) + "-01" : date);
  for (let ts = first; ts <= last; ts += day) {
    const date = key(iso(ts));
    bins.set(date, { date, created: 0, resolved: 0, closed: 0 });
  }
  const add = (
    date: string,
    created: number,
    resolved: number,
    closed: number,
  ) => {
    if (date < iso(first) || date > iso(last)) return;
    const point = bins.get(key(date));
    if (point) {
      point.created += created;
      point.resolved += resolved;
      point.closed += closed;
    }
  };
  if (events)
    for (const event of events)
      add(event.date, event.created, event.resolved, event.closed);
  else for (const t of rows) add(iso(Date.parse(t.created_at)), 1, 0, 0);
  return [...bins.values()].map((point) => ({
    ...point,
    label: dateText(point.date, monthly),
  }));
}
