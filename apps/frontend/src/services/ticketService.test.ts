import { beforeEach, describe, expect, it, vi } from "vitest";
import { buildTicketQuery, ticketService } from "./ticketService";
const response = { public_id: "ticket-uuid", reference: "TCK-1", title: "Incident", description: "Description valide", status: "open", priority: "medium", category: null, product: null, client: { public_id: "client", first_name: "Y", last_name: "B", role: "client" }, assigned_technician: null, resolution_summary: null, resolved_at: null, closed_at: null, created_at: "2026-01-01", updated_at: "2026-01-01" };
describe("ticketService", () => {
  beforeEach(() => vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify(response), { status: 200, headers: { "Content-Type": "application/json" } }))));
  it("construit les filtres supportés", () => expect(buildTicketQuery({ page: 2, page_size: 20, status: "open", priority: "high", assigned: false, search: "Sage 100" })).toContain("status=open&priority=high&search=Sage+100&assigned=false"));
  it("borne la pagination", () => expect(buildTicketQuery({ page: 0, page_size: 500 })).toBe("page=1&page_size=100"));
  it("crée sans priorité ni identifiant client", async () => { await ticketService.create({ title: "Incident", description: "Description valide" }); const body = JSON.parse(String(vi.mocked(fetch).mock.calls[0][1]?.body)); expect(body).toEqual({ title: "Incident", description: "Description valide" }); expect(body.client_id).toBeUndefined(); expect(body.priority).toBeUndefined(); });
  it("appelle take", async () => { await ticketService.take("abc"); expect(String(vi.mocked(fetch).mock.calls[0][0])).toContain("/tickets/abc/take"); });
  it("envoie le résumé de résolution", async () => { await ticketService.resolve("abc", "Correction validée"); expect(JSON.parse(String(vi.mocked(fetch).mock.calls[0][1]?.body))).toEqual({ resolution_summary: "Correction validée" }); });
  it("envoie l'UUID public à l'affectation", async () => { await ticketService.assign("abc", "tech-public"); expect(JSON.parse(String(vi.mocked(fetch).mock.calls[0][1]?.body))).toEqual({ technician_public_id: "tech-public" }); });
});
