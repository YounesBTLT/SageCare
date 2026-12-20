import { render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { describe, expect, it, vi } from "vitest";
import { AdminCreateUserForm } from "./AdminCreateUserForm";
import { AdminUsersTable } from "./AdminUsersTable";
import type { UserListItem } from "@/types/user";

const user: UserListItem = {
  public_id: "11111111-1111-4111-8111-111111111111", email: "client@example.com",
  first_name: "Claire", last_name: "Client", role: "client", is_active: true,
  is_verified: true, last_login_at: null, created_at: "2026-01-01T00:00:00Z",
  updated_at: "2026-01-01T00:00:00Z",
};

describe("rôles de l'administration", () => {
  it("affiche le rôle Client sans permettre sa modification", () => {
    const onRole = vi.fn();
    render(<MemoryRouter><AdminUsersTable users={[user]} busy={null} onToggle={vi.fn()} onRole={onRole} /></MemoryRouter>);
    expect(screen.getByText("Client")).toBeInTheDocument();
    expect(screen.queryByText(/rôle non modifiable/i)).not.toBeInTheDocument();
    expect(screen.queryByRole("combobox", { name: /Modifier le rôle/ })).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Désactiver Claire Client/ })).toBeEnabled();
    expect(screen.getByRole("link", { name: /Consulter Claire Client/ })).toBeInTheDocument();
    expect(onRole).not.toHaveBeenCalled();
  });

  it.each(["technician", "admin"] as const)("conserve le sélecteur pour un %s", (role) => {
    render(<MemoryRouter><AdminUsersTable users={[{ ...user, role }]} busy={null} onToggle={vi.fn()} onRole={vi.fn()} /></MemoryRouter>);
    const select = screen.getByRole("combobox", { name: /Modifier le rôle/ });
    const values = within(select).getAllByRole("option").map((option) => (option as HTMLOptionElement).value);
    expect(values).toEqual(["technician", "admin"]);
    expect(select).toHaveValue(role);
  });

  it("conserve les trois rôles lors de la création", () => {
    render(<AdminCreateUserForm onCreated={vi.fn()} onCancel={vi.fn()} />);
    const select = screen.getByRole("combobox", { name: "Rôle du nouvel utilisateur" });
    const values = within(select).getAllByRole("option").map((option) => (option as HTMLOptionElement).value);
    expect(values).toEqual(["client", "technician", "admin"]);
  });
});
