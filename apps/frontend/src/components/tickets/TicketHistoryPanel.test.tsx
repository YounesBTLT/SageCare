import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { TicketHistoryPanel } from "@/components/tickets/TicketHistoryPanel";
import { ticketHistoryService } from "@/services/ticketHistoryService";
vi.mock("@/services/ticketHistoryService", () => ({
  ticketHistoryService: { list: vi.fn() },
}));
describe("TicketHistoryPanel", () => {
  it("ne fabrique pas une ancienne valeur quand elle est absente du flux client", async () => {
    vi.mocked(ticketHistoryService.list).mockResolvedValueOnce({
      items: [
        {
          public_id: "history",
          event_type: "status_changed",
          field_name: "status",
          old_value: null,
          new_value: "in_progress",
          actor: null,
          created_at: "2026-07-18T10:00:00Z",
        },
      ],
      page: 1,
      page_size: 20,
      total: 1,
      total_pages: 1,
    });
    render(
      <TicketHistoryPanel ticketId="sample" role="client" refreshKey={0} />,
    );
    expect(await screen.findByText("En cours")).toBeVisible();
    expect(screen.queryByText(/Non renseigné/)).toBeNull();
  });
  beforeEach(() =>
    vi.mocked(ticketHistoryService.list).mockResolvedValue({
      items: [
        {
          public_id: "history-uuid",
          event_type: "status_changed",
          field_name: "status",
          old_value: "open",
          new_value: "in_progress",
          actor: {
            public_id: "actor-uuid",
            first_name: "Ada",
            last_name: "Admin",
            role: "admin",
          },
          created_at: "2026-07-18T10:00:00Z",
        },
        {
          public_id: "priority-uuid",
          event_type: "priority_changed",
          field_name: "priority",
          old_value: "medium",
          new_value: "high",
          actor: null,
          created_at: "2026-07-18T11:00:00Z",
        },
      ],
      page: 1,
      page_size: 20,
      total: 2,
      total_pages: 1,
    }),
  );
  it("affiche la timeline et les libellés métier sans identifiants", async () => {
    render(<TicketHistoryPanel ticketId="t" role="admin" refreshKey={0} />);
    expect(await screen.findByText("Statut modifié")).toBeInTheDocument();
    expect(screen.getByText("Ouvert → En cours")).toBeInTheDocument();
    expect(screen.getByText("Moyenne → Haute")).toBeInTheDocument();
    expect(screen.queryByText("history-uuid")).not.toBeInTheDocument();
  });
  it("impose public_only dans la requête client", async () => {
    render(<TicketHistoryPanel ticketId="t" role="client" refreshKey={0} />);
    await screen.findByText("Statut modifié");
    expect(ticketHistoryService.list).toHaveBeenCalledWith(
      "t",
      expect.objectContaining({ public_only: true }),
    );
  });
});
