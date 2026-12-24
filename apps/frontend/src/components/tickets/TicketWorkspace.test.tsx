import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { vi, it, expect } from "vitest";
import { MemoryRouter } from "react-router";
import { TicketListView } from "./TicketListView";
import { ClientNewTicketPage } from "@/pages/client/ClientNewTicketPage";
import { ticketService } from "@/services/ticketService";
import { ticketAttachmentService } from "@/services/ticketAttachmentService";
import { transitions } from "@/utils/ticketPermissions";
import type { AuthUser } from "@/types/auth";
import type { TicketDetail } from "@/types/ticket";
vi.mock("@/features/auth/auth-context", () => ({
  useAuth: () => ({ user: { public_id: "tech", role: "technician" } }),
}));
vi.mock("@/services/ticketService", () => ({
  ticketService: { list: vi.fn(), resolve: vi.fn(), create: vi.fn() },
}));
vi.mock("@/services/ticketAttachmentService", () => ({
  ticketAttachmentService: { upload: vi.fn() },
}));
const tech = {
  public_id: "tech",
  role: "technician",
  first_name: "Anne",
  last_name: "Martin",
} as AuthUser;
const t = {
  public_id: "one",
  reference: "T-1",
  title: "Erreur sur facture",
  created_at: new Date().toISOString(),
  updated_at: new Date().toISOString(),
  priority: "high",
  status: "in_progress",
  assigned_technician: tech,
  client: { ...tech, public_id: "customer" },
} as unknown as TicketDetail;
it("limite les transitions au rôle et à l’affectation", () => {
  expect(transitions({ ...tech, public_id: "other" }, t)).toEqual([]);
  expect(
    transitions({ ...tech, role: "client" }, { ...t, status: "resolved" }),
  ).toEqual([]);
  for (const status of ["open", "waiting_client"] as const) {
    expect(transitions(tech, { ...t, status })).toEqual(["in_progress"]);
    expect(transitions({ ...tech, role: "admin" }, { ...t, status })).toContain(
      "cancelled",
    );
  }
});
it("refuse la fermeture directe et attend le résumé avant de résoudre", async () => {
  Object.defineProperty(HTMLDialogElement.prototype, "showModal", {
    configurable: true,
    value: function () {
      this.open = true;
    },
  });
  vi.mocked(ticketService.list).mockResolvedValue({
    items: [t],
    total: 1,
    page: 1,
    page_size: 100,
    total_pages: 1,
  });
  vi.mocked(ticketService.resolve).mockResolvedValue({
    ...t,
    status: "resolved",
  });
  render(
    <MemoryRouter initialEntries={["/technician/tickets?view=board"]}>
      <TicketListView role="technician" />
    </MemoryRouter>,
  );
  const card = await screen.findByRole("article");
  const dataTransfer = { setData: vi.fn(), getData: () => t.public_id };
  function move(name: string) {
    fireEvent.dragStart(card, { dataTransfer });
    fireEvent.drop(
      screen
        .getByText(name, { selector: "section[data-drop] span" })
        .closest("section")!,
      { dataTransfer },
    );
  }
  move("Fermé");
  expect(document.querySelector("dialog")).toBeNull();
  move("Résolu");
  expect(ticketService.resolve).not.toHaveBeenCalled();
  fireEvent.change(screen.getByLabelText(/Résumé de résolution/), {
    target: { value: "Corrigé" },
  });
  fireEvent.click(screen.getByRole("button", { name: /Confirmer/ }));
  await waitFor(() =>
    expect(ticketService.resolve).toHaveBeenCalledWith("one", "Corrigé"),
  );
});
it("réessaie le fichier sans recréer le ticket", async () => {
  vi.mocked(ticketService.create).mockResolvedValue(t);
  vi.mocked(ticketAttachmentService.upload).mockRejectedValue(
    new Error("offline"),
  );
  const { container } = render(
    <MemoryRouter>
      <ClientNewTicketPage />
    </MemoryRouter>,
  );
  fireEvent.change(screen.getByLabelText(/Titre/), {
    target: { value: t.title },
  });
  fireEvent.change(screen.getByLabelText(/Description détaillée/), {
    target: { value: "La facture est bloquée" },
  });
  fireEvent.change(container.querySelector("input[type=file]")!, {
    target: {
      files: [new File(["pdf"], "preuve.pdf", { type: "application/pdf" })],
    },
  });
  fireEvent.click(screen.getByText("Créer le ticket"));
  fireEvent.click(await screen.findByText("Réessayer l’envoi"));
  await waitFor(() =>
    expect(ticketAttachmentService.upload).toHaveBeenCalledTimes(2),
  );
  expect(ticketService.create).toHaveBeenCalledTimes(1);
});
