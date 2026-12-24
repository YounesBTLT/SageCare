import { useCallback, useEffect, useState } from "react";
import { Clock3 } from "lucide-react";
import { ErrorState } from "@/components/common/ErrorState";
import { LoadingState } from "@/components/common/LoadingState";
import { Timeline } from "@/components/tickets/Timeline";
import { ticketHistoryService } from "@/services/ticketHistoryService";
import type { AuthUserRole } from "@/types/auth";
import type { TicketHistoryItem } from "@/types/ticketHistory";
import {
  getTicketHistoryLabel,
  getTicketRoleLabel,
  getTicketValueLabel,
} from "@/utils/ticketLabels";

export function TicketHistoryPanel({
  ticketId,
  role,
  refreshKey,
}: {
  ticketId: string;
  role: AuthUserRole;
  refreshKey: number;
}) {
  const [items, setItems] = useState<TicketHistoryItem[]>([]),
    [page, setPage] = useState(1),
    [pages, setPages] = useState(0),
    [loading, setLoading] = useState(true),
    [error, setError] = useState<unknown>(null);
  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await ticketHistoryService.list(ticketId, {
        page,
        page_size: 20,
        sort_order: "asc",
        ...(role === "client" ? { public_only: true } : {}),
      });
      setItems(data.items);
      setPages(data.total_pages);
    } catch (reason) {
      setError(reason);
    } finally {
      setLoading(false);
    }
  }, [ticketId, page, role, refreshKey]);
  useEffect(() => {
    void load();
  }, [load]);
  return (
    <section className="bg-white rounded-2xl border border-slate-200 p-5">
      <h2 className="text-xs font-semibold text-slate-600 uppercase tracking-wide mb-4 flex items-center gap-2">
        <Clock3 size={13} />
        Historique
      </h2>
      {loading ? (
        <LoadingState />
      ) : error ? (
        <ErrorState
          message="L’historique est temporairement indisponible."
          onRetry={() => void load()}
        />
      ) : items.length === 0 ? (
        <p className="py-8 text-center text-xs text-slate-500">
          Aucun événement disponible.
        </p>
      ) : (
        <Timeline>
          {items.map((item) => (
            <HistoryItem key={item.public_id} item={item} />
          ))}
        </Timeline>
      )}
      {pages > 1 && (
        <nav
          aria-label="Pagination de l’historique"
          className="flex flex-wrap justify-center gap-3 text-xs mt-5"
        >
          <button disabled={page <= 1} onClick={() => setPage((v) => v - 1)}>
            Précédente
          </button>
          <span>
            Page {page} sur {pages}
          </span>
          <button
            disabled={page >= pages}
            onClick={() => setPage((v) => v + 1)}
          >
            Suivante
          </button>
        </nav>
      )}
    </section>
  );
}
function HistoryItem({ item }: { item: TicketHistoryItem }) {
  const oldLabel = getTicketValueLabel(item.field_name, item.old_value),
    newLabel = getTicketValueLabel(item.field_name, item.new_value);
  return (
    <article className="tk-event relative pl-9">
      <span className="absolute left-1.5 top-1.5 w-3 h-3 bg-blue-100 border-2 border-[#1B4F8A] rounded-full" />
      <div className="text-xs">
        <div className="font-semibold text-slate-700">
          {getTicketHistoryLabel(item.event_type)}
        </div>
        {(oldLabel || newLabel) &&
          item.field_name !== "assigned_technician" && (
            <p className="text-slate-600 mt-1">
              {oldLabel && newLabel
                ? `${oldLabel} → ${newLabel}`
                : newLabel || `Ancienne valeur · ${oldLabel}`}
            </p>
          )}
        <p className="text-[11px] text-slate-400 mt-1">
          {item.actor
            ? `${item.actor.first_name} ${item.actor.last_name} · ${getTicketRoleLabel(item.actor.role)}`
            : "Système"}{" "}
          · {new Date(item.created_at).toLocaleString("fr-FR")}
        </p>
      </div>
    </article>
  );
}
