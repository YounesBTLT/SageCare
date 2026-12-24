import { MemoryRouter } from "react-router";
import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { Topbar } from "@/components/layout/Topbar";
let count = 0;
vi.mock("@/features/notifications/notification-context", () => ({
  useNotificationCount: () => ({ unreadCount: count }),
}));
vi.mock("@/components/layout/UserMenu", () => ({ UserMenu: () => null }));
describe("Topbar notifications", () => {
  it("masque le badge à zéro", () => {
    count = 0;
    render(
      <MemoryRouter>
        <Topbar role="client" onOpenMenu={vi.fn()} />
      </MemoryRouter>,
    );
    expect(
      screen.queryByLabelText(/notifications non lues/),
    ).not.toBeInTheDocument();
  });
  it("affiche le compteur réel et borne à 99+", () => {
    count = 120;
    render(
      <MemoryRouter>
        <Topbar role="client" onOpenMenu={vi.fn()} />
      </MemoryRouter>,
    );
    expect(
      screen.getByLabelText("120 notifications non lues"),
    ).toHaveTextContent("99+");
  });
});
