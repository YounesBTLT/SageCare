import { describe, it, expect, vi, afterEach } from "vitest";
import { duration, groupTickets, trend, urgent } from "./metrics";
import { ticketService } from "@/services/ticketService";
import { readTickets } from "./useSnapshot";
import type { TicketListItem } from "@/types/ticket";

afterEach(() => vi.restoreAllMocks());
describe("Règles de présentation des tickets", () => {
  it("préserve la différence entre absence de délai, zéro et arrondi", () => {
    expect(duration(null)).toBe("Indisponible");
    expect(duration(0)).toBe("0 min");
    expect(duration(0.34)).toBe("20 min");
    expect(duration(1.999)).toBe("2 h");
  });
  it("sépare les urgences actives des dossiers terminés", () => {
    for (const status of ["resolved", "closed", "cancelled"])
      expect(urgent({ status, priority: "critical" } as TicketListItem)).toBe(
        false,
      );
    for (const status of ["open", "waiting_client", "in_progress"])
      expect(urgent({ status, priority: "critical" } as TicketListItem)).toBe(
        true,
      );
    expect(urgent({ status: "open", priority: "high" } as TicketListItem)).toBe(
      false,
    );
  });
  it("garde les catégories manquantes dans le dénominateur", () => {
    const rows = [
      { category: null },
      { category: " " },
      { category: " ERP " },
    ] as TicketListItem[];
    const g = groupTickets(rows, "category");
    expect(g.map((x) => x.label)).toEqual(["Sans catégorie", "ERP"]);
    expect(g.flatMap((x) => x.items)).toEqual(rows);
  });
  it("respecte les bornes UTC et les jours sans événements", () => {
    const points = trend(
      [
        { created_at: "2026-01-01T01:00:00+02:00" },
        { created_at: "2026-01-01T00:00:00Z" },
      ] as TicketListItem[],
      undefined,
      7,
      "2026-01-07T18:00:00Z",
    );
    expect(points).toHaveLength(7);
    expect(points.map((x) => x.created)).toEqual([1, 0, 0, 0, 0, 0, 0]);
  });
  it("ne mélange pas les résolutions et les clôtures", () => {
    const points = trend(
      [],
      [
        { date: "2026-02-10", created: 0, resolved: 1, closed: 0 },
        { date: "2026-02-11", created: 0, resolved: 0, closed: 1 },
      ],
      365,
      "2026-03-01T00:00:00Z",
    );
    expect(points.find((x) => x.date === "2026-02-01")).toMatchObject({
      created: 0,
      resolved: 1,
      closed: 1,
    });
  });
  it("conserve le périmètre technicien sur toutes les pages et refuse les doublons", async () => {
    const list = vi
      .spyOn(ticketService, "list")
      .mockImplementation(async (p) => ({
        page: p?.page || 1,
        page_size: 1,
        total_pages: 2,
        total: 2,
        items: [{ public_id: String(p?.page || 1) } as TicketListItem],
      }));
    expect(await readTickets("technician", () => false)).toHaveLength(2);
    expect(list.mock.calls.every(([p]) => p?.assigned === true)).toBe(true);
    list.mockResolvedValue({
      page: 1,
      page_size: 1,
      total_pages: 2,
      total: 2,
      items: [{ public_id: "same" } as TicketListItem],
    });
    await expect(readTickets("client", () => false)).rejects.toThrow(
      "Liste incomplète",
    );
  });
});
