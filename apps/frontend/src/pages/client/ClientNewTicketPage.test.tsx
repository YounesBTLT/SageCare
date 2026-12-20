import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { describe, expect, it, vi } from "vitest";
import { ClientNewTicketPage } from "./ClientNewTicketPage";
import { ticketService } from "@/services/ticketService";
vi.mock("@/services/ticketService", () => ({ ticketService: { create: vi.fn() } }));
describe("création client d'un ticket", () => {
  it("ne présente pas la priorité et ne l'envoie pas", async () => {
    vi.mocked(ticketService.create).mockResolvedValue({ public_id: "ticket-1" } as never);
    render(<MemoryRouter><ClientNewTicketPage /></MemoryRouter>);
    expect(screen.queryByLabelText(/Priorité/)).not.toBeInTheDocument();
    fireEvent.change(screen.getByLabelText(/Titre/), { target: { value: "Incident Sage" } });
    fireEvent.change(screen.getByLabelText(/Description détaillée/), { target: { value: "Description suffisamment longue" } });
    fireEvent.click(screen.getByRole("button", { name: /Créer le ticket/ }));
    await waitFor(() => expect(ticketService.create).toHaveBeenCalled());
    expect(ticketService.create).toHaveBeenCalledWith({ title: "Incident Sage", description: "Description suffisamment longue", product: null, category: null });
    expect(ticketService.create).not.toHaveBeenCalledWith(expect.objectContaining({ priority: expect.anything() }));
  });
});
