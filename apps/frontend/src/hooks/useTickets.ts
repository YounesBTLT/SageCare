import { useCallback, useEffect, useRef, useState } from "react";
import { ticketService } from "@/services/ticketService";
import type { TicketListResponse, TicketQueryParams } from "@/types/ticket";

export function useTickets(params: TicketQueryParams, board = false) {
  const [data, setData] = useState<TicketListResponse | null>(null),
    [loading, setLoading] = useState(true),
    [error, setError] = useState<unknown>(null);
  const seq = useRef(0);
  const query = JSON.stringify(params);
  const reload = useCallback(async () => {
    const id = ++seq.current;
    setLoading(true);
    setError(null);
    try {
      const filters: TicketQueryParams = JSON.parse(query);
      const result = await ticketService.list(filters);
      if (id !== seq.current) return;
      if (board) {
        const items = [...result.items];
        for (let page = 2; page <= result.total_pages; page++) {
          const next = await ticketService.list({ ...filters, page });
          if (id !== seq.current) return;
          if (next.total !== result.total) throw new Error("Liste modifiée");
          items.push(...next.items);
        }
        if (
          items.length !== result.total ||
          new Set(items.map((t) => t.public_id)).size !== result.total
        )
          throw new Error("Liste incomplète");
        setData({ ...result, items });
      } else setData(result);
    } catch (e) {
      if (id === seq.current) setError(e);
    } finally {
      if (id === seq.current) setLoading(false);
    }
  }, [query, board]);
  useEffect(() => {
    void reload();
    return () => {
      seq.current++;
    };
  }, [reload]);
  return { data, loading, error, reload };
}
