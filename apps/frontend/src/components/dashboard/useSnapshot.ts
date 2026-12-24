import { useState, useEffect } from "react";
import { ticketService } from "@/services/ticketService";
import type { TicketListItem } from "@/types/ticket";
import type { Scope } from "./metrics";

export async function readTickets(role: Scope, stop: () => boolean) {
  const params = {
    ...(role === "technician" ? { assigned: true } : {}),
    page_size: 100,
    sort_by: "updated_at" as const,
    sort_order: "desc" as const,
  };
  const first = await ticketService.list(params);
  const items = [...first.items];
  for (let page = 2; page <= first.total_pages; page++) {
    if (stop()) return null;
    const next = await ticketService.list({ ...params, page });
    if (next.total !== first.total) throw new Error("Liste modifiée");
    items.push(...next.items);
  }
  if (
    new Set(items.map((t) => t.public_id)).size !== first.total ||
    items.length !== first.total
  )
    throw new Error("Liste incomplète");
  return items;
}

export function useSnapshot(role: Scope, revision: string, expected: number) {
  const [state, set] = useState<{ rows?: TicketListItem[]; failed?: boolean }>(
    {},
  );
  useEffect(() => {
    if (expected === 0) return;
    let stopped = false;
    set({});
    readTickets(role, () => stopped)
      .then((rows) => {
        if (!stopped && rows)
          set(rows.length === expected ? { rows } : { failed: true });
      })
      .catch(() => {
        if (!stopped) set({ failed: true });
      });
    return () => {
      stopped = true;
    };
  }, [role, revision, expected]);
  return state;
}
