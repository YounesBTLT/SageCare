import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AdminDashboardPage } from "@/pages/admin/AdminDashboardPage";
import { useAdminDashboard } from "@/hooks/useAdminDashboard";

vi.mock("@/hooks/useAdminDashboard", () => ({ useAdminDashboard: vi.fn() }));

const reload = vi.fn();
const emptyDashboard = {
  kpis: {
    total_users: 0, active_users: 0, total_clients: 0, total_technicians: 0,
    total_tickets: 0, open_tickets: 0, in_progress_tickets: 0,
    waiting_client_tickets: 0, resolved_tickets: 0, closed_tickets: 0,
    critical_tickets: 0, unassigned_tickets: 0,
    average_resolution_time_hours: null,
  },
  status_distribution: [], priority_distribution: [], ticket_trend: [],
  technician_workload: [], generated_at: "2026-08-14T12:00:00Z",
};

describe("AdminDashboardPage", () => {
  beforeEach(() => { vi.clearAllMocks(); });

  it("affiche le chargement", () => {
    vi.mocked(useAdminDashboard).mockReturnValue({ data: null, loading: true, error: null, reload });
    render(<AdminDashboardPage />);
    expect(screen.getByText(/Chargement/i)).toBeInTheDocument();
  });

  it("affiche les statistiques à zéro et les listes vides sans planter", () => {
    vi.mocked(useAdminDashboard).mockReturnValue({ data: emptyDashboard, loading: false, error: null, reload });
    render(<AdminDashboardPage />);
    expect(screen.getByRole("heading", { name: "Vue d'ensemble" })).toBeInTheDocument();
    expect(screen.getByText("Aucune donnée disponible pour cette période.")).toBeInTheDocument();
    expect(screen.getByText("Aucun technicien disponible.")).toBeInTheDocument();
    expect(screen.getAllByText("0").length).toBeGreaterThan(0);
  });

  it("affiche l'erreur et relance la récupération", () => {
    vi.mocked(useAdminDashboard).mockReturnValue({ data: null, loading: false, error: new Error("failure"), reload });
    render(<AdminDashboardPage />);
    expect(screen.getByText("Une erreur inattendue est survenue.")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Réessayer" }));
    expect(reload).toHaveBeenCalledTimes(1);
  });
});
