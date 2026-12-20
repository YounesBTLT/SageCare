import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { TicketDetailView } from "@/components/tickets/TicketDetailView";
import { ticketService } from "@/services/ticketService";
import type { AuthUserRole } from "@/types/auth";

let currentRole: AuthUserRole = "client";

vi.mock("@/features/auth/auth-context", () => ({
  useAuth: () => ({
    user: {
      public_id: "user-1",
      first_name: "Ada",
      last_name: "Lovelace",
      email: "ada@example.com",
      role: currentRole,
    },
    isLoading: false,
  }),
}));

vi.mock("@/services/ticketService", () => ({
  ticketService: {
    get: vi.fn(),
    take: vi.fn(),
    resolve: vi.fn(),
    close: vi.fn(),
    status: vi.fn(),
    priority: vi.fn(),
    update: vi.fn(),
  },
}));

vi.mock("@/components/tickets/TicketHistoryPanel", () => ({
  TicketHistoryPanel: () => <section>Historique du ticket</section>,
}));

vi.mock("@/components/tickets/TicketAttachmentsPanel", () => ({
  TicketAttachmentsPanel: () => <section>Pièces jointes générales</section>,
}));

vi.mock("@/components/tickets/AdminTicketAssignment", () => ({
  AdminTicketAssignment: () => <section>Affectation administrative</section>,
}));

const ticket = {
  public_id: "ticket-1",
  reference: "TCK-001",
  title: "Erreur de validation",
  description: "Description complète du problème rencontré.",
  status: "open",
  priority: "medium",
  category: "Technique",
  product: "Sage 100",
  client: { public_id: "client-1", first_name: "Client", last_name: "Test", role: "client" },
  assigned_technician: null,
  resolution_summary: null,
  created_at: "2026-07-25T10:00:00Z",
  updated_at: "2026-07-25T10:00:00Z",
  resolved_at: null,
  closed_at: null,
};

describe.each(["client", "technician", "admin"] as const)(
  "TicketDetailView pour le rôle %s",
  role => {
    beforeEach(() => {
      currentRole = role;
      vi.clearAllMocks();
      vi.mocked(ticketService.get).mockResolvedValue(ticket as never);
    });

    it("conserve l’historique et les pièces jointes sans rendre la conversation", async () => {
      render(
        <MemoryRouter initialEntries={[`/${role}/tickets/ticket-1`]}>
          <Routes>
            <Route path={`/${role}/tickets/:ticketId`} element={<TicketDetailView role={role} />} />
          </Routes>
        </MemoryRouter>,
      );

      expect(await screen.findByText("Erreur de validation")).toBeInTheDocument();
      expect(screen.getByText("Historique du ticket")).toBeInTheDocument();
      expect(screen.getByText("Pièces jointes générales")).toBeInTheDocument();
      expect(screen.queryByLabelText("Conversation du ticket")).not.toBeInTheDocument();
      expect(screen.queryByText(/Aucun message n’a encore été ajouté/)).not.toBeInTheDocument();
      expect(screen.queryByPlaceholderText(/Ajouter un message/)).not.toBeInTheDocument();
      expect(screen.queryByLabelText(/Joindre un fichier au message/)).not.toBeInTheDocument();
    });
  },
);
