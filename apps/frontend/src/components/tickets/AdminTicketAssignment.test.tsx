import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { AdminTicketAssignment } from "./AdminTicketAssignment";
import { userService } from "@/services/userService";
import { ApiError } from "@/services/api-client";
vi.mock("@/services/userService", () => ({ userService: { getTechnicians: vi.fn() } }));
const active = { public_id: "tech-1", first_name: "Ada", last_name: "Tech", email: "ada@example.com", role: "technician", is_active: true };
const inactive = { ...active, public_id: "tech-2", first_name: "Inactif", is_active: false };
const base = { public_id: "ticket-1", assigned_technician: null } as never;
describe("affectation administrative", () => {
  it("charge les techniciens actifs puis affecte avec l'UUID public", async () => {
    vi.mocked(userService.getTechnicians).mockResolvedValue({ items: [active, inactive], page: 1, page_size: 100, total: 2, total_pages: 1 } as never);
    const onAssign = vi.fn().mockResolvedValue(undefined);
    render(<AdminTicketAssignment ticket={base} busy={false} onAssign={onAssign} />);
    const select = await screen.findByRole("combobox", { name: "Technicien à affecter" });
    expect(screen.getByRole("option", { name: /Ada Tech/ })).toBeInTheDocument();
    expect(screen.queryByRole("option", { name: /Inactif/ })).not.toBeInTheDocument();
    fireEvent.change(select, { target: { value: "tech-1" } });
    fireEvent.click(screen.getByRole("button", { name: "Affecter" }));
    await waitFor(() => expect(onAssign).toHaveBeenCalledWith("tech-1"));
    expect(await screen.findByRole("status")).toHaveTextContent("Ticket affecté avec succès");
  });

  it("affiche proprement une erreur backend", async () => {
    vi.mocked(userService.getTechnicians).mockResolvedValue({ items: [active], page: 1, page_size: 100, total: 1, total_pages: 1 } as never);
    const onAssign = vi.fn().mockRejectedValue(new ApiError(409, "ASSIGNMENT_CONFLICT", "Affectation impossible."));
    render(<AdminTicketAssignment ticket={base} busy={false} onAssign={onAssign} />);
    const select = await screen.findByRole("combobox", { name: "Technicien à affecter" });
    fireEvent.change(select, { target: { value: "tech-1" } });
    fireEvent.click(screen.getByRole("button", { name: "Affecter" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Affectation impossible.");
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
  });
});
