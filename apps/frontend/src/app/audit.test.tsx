import { it, expect, vi, beforeEach, afterEach } from "vitest";
import {
  render,
  screen,
  fireEvent,
  waitFor,
  within,
} from "@testing-library/react";
import { MemoryRouter, useLocation } from "react-router";
import { AppRouter } from "./router";
const auth = vi.hoisted(() => ({
  signedIn: true,
  user: {
    public_id: "test",
    role: "admin",
    first_name: "Alex",
    last_name: "Test",
    email: "test@example.org",
    is_active: true,
  },
}));
vi.mock("@/features/auth/auth-context", () => ({
  useAuth: () => (auth.signedIn ? auth : { user: null, isLoading: false }),
  homeByRole: {
    client: "/client/dashboard",
    admin: "/admin/dashboard",
    technician: "/technician/dashboard",
  },
}));
vi.mock("@/features/notifications/notification-context", () => ({
  useNotificationCount: () => ({ unreadCount: 0, reloadCount: vi.fn() }),
}));
const record = {
  article_uid: "sample",
  probleme: "Blocage index",
  produit: "Sage 100",
  source_url: "https://example.org",
  type_document: "erreur_solution",
  updated_at: "2026-01-01",
  etapes_resolution: null,
};
const empty = { items: [], page: 1, page_size: 12, total: 0, total_pages: 0 };
beforeEach(() => {
  auth.signedIn = true;
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string) => {
      const path = url.split("?")[0];
      const response = path.endsWith("/sage-articles/sample")
        ? record
        : path.endsWith("/sage-articles")
          ? { ...empty, items: [record], page: 2, total: 20, total_pages: 2 }
          : path.endsWith("/dashboard")
            ? {
                kpis: {
                  total_users: 0,
                  active_users: 0,
                  total_clients: 0,
                  total_technicians: 0,
                  waiting_client_tickets: 0,
                  closed_tickets: 0,
                  unassigned_tickets: 0,
                  average_resolution_time_hours: null,
                  total_tickets: 0,
                  open_tickets: 0,
                  in_progress_tickets: 0,
                  critical_tickets: 0,
                  resolved_tickets: 0,
                },
                ticket_trend: [],
                status_distribution: [],
                priority_distribution: [],
                technician_workload: [],
                generated_at: new Date().toISOString(),
              }
            : empty;
      return new Response(JSON.stringify(response), { status: 200 });
    }),
  );
});
afterEach(() => vi.unstubAllGlobals());
function Location() {
  const loc = useLocation();
  return <output data-testid="path">{loc.pathname + loc.search}</output>;
}
function openPage(role: string, path: string) {
  auth.user.role = role;
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AppRouter />
      <Location />
    </MemoryRouter>,
  );
}
it.each(["technician", "admin"])(
  "revient sur la bonne page de la base pour %s",
  async (role) => {
    const path = "/" + role + "/knowledge?produit=Sage+100&page=2";
    openPage(role, path);
    const link = await screen.findByRole("link", {
      name: /Lire — Blocage index/,
    });
    fireEvent.click(link);
    expect(
      await screen.findByRole("heading", { name: "Blocage index" }),
    ).toBeInTheDocument();
    const back = screen.getByRole("link", { name: /Retour à la base/ });
    expect(back).toHaveAttribute("href", path);
    fireEvent.click(back);
    await screen.findByRole("link", { name: /Lire — Blocage index/ });
    await new Promise((resolve) => setTimeout(resolve, 450));
    expect(screen.getByTestId("path").textContent).toEqual(path);
  },
);
it.each(["client", "technician", "admin"])(
  "affiche la file et le Kanban du rôle %s",
  async (role) => {
    openPage(role, "/" + role + "/tickets");
    fireEvent.click(await screen.findByRole("button", { name: "Kanban" }));
    await waitFor(() =>
      expect(screen.getByTestId("path").textContent).toContain("view=board"),
    );
    expect(screen.getByRole("button", { name: "Kanban" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
  },
);
it.each(["client", "technician", "admin"])(
  "bloque une route hors périmètre pour %s",
  async (role) => {
    openPage(role, role === "admin" ? "/client/tickets/new" : "/admin/users");
    await waitFor(() =>
      expect(screen.getByTestId("path").textContent).toEqual(
        "/" + role + "/dashboard",
      ),
    );
    expect(
      screen.queryByRole("heading", { name: "Créer un ticket" }),
    ).toBeNull();
  },
);
it("ouvre le formulaire de création depuis la file client", async () => {
  openPage("client", "/client/tickets");
  fireEvent.click(
    within(screen.getByRole("main")).getByRole("link", {
      name: "Nouveau ticket",
    }),
  );
  expect(
    await screen.findByLabelText(/Description détaillée/),
  ).toBeInTheDocument();
});
it.each([
  ["admin", "/admin/users", "Utilisateurs"],
  ["admin", "/admin/logs", "Journaux"],
  ["admin", "/admin/settings", "Paramètres"],
  ["admin", "/admin/notifications", "Notifications"],
  ["client", "/client/notifications", "Notifications"],
  ["technician", "/technician/notifications", "Notifications"],
  ["technician", "/technician/knowledge/new", "Nouvel article"],
  ["technician", "/technician/knowledge/sample/edit", "Modification"],
  ["technician", "/technician/knowledge/sample/review", "Révision"],
  ["client", "/access-denied", "Accès refusé"],
  ["client", "/404", "Page introuvable"],
])("monte la page %s %s", async (role, path, title) => {
  openPage(role, path);
  expect(
    await screen.findByRole("heading", { name: new RegExp(title, "i") }),
  ).toBeVisible();
  expect(screen.getByTestId("path").textContent).toEqual(path);
});

it("propose de recharger le profil administré lors d’une erreur serveur", async () => {
  vi.mocked(fetch).mockResolvedValueOnce(new Response("{}", { status: 503 }));
  openPage("admin", "/admin/users/test");
  expect(await screen.findByRole("alert")).toHaveTextContent(/indisponible/);
  expect(screen.getByRole("button", { name: "Réessayer" })).toBeVisible();
});
it("indique que la récupération du mot de passe nécessite un administrateur", async () => {
  openPage("client", "/forgot-password");
  expect(
    await screen.findByText(/Contactez un administrateur/),
  ).toBeInTheDocument();
});
it.each([
  ["client", "/client/dashboard", "Bonjour, Alex"],
  ["technician", "/technician/dashboard", "Mon tableau de bord"],
  ["admin", "/admin/dashboard", "Vue d'ensemble"],
  ["client", "/client/profile", "Mon profil"],
  ["technician", "/technician/profile", "Mon profil"],
  ["admin", "/admin/profile", "Mon profil"],
  ["client", "/client/chat", "Assistant SageCare"],
  ["technician", "/technician/chat", "Assistant SageCare"],
  ["client", "/client/knowledge", "Assistant SageCare"],
])("affiche la rubrique %s %s", async (role, path, title) => {
  openPage(role, path);
  expect(
    await screen.findByRole(
      "heading",
      { name: new RegExp(title, "i") },
      { timeout: 5000 },
    ),
  ).toBeVisible();
  if (path === "/client/knowledge")
    expect(screen.getByTestId("path").textContent).toEqual("/client/chat");
});
it.each(["client", "technician", "admin"])(
  "redirige une session %s absente vers la connexion",
  async (role) => {
    auth.signedIn = false;
    openPage(role, "/" + role + "/tickets");
    expect(
      await screen.findByRole("heading", { name: "Connectez-vous" }),
    ).toBeVisible();
    expect(screen.getByTestId("path").textContent).toBe("/login");
  },
);
it("évite un faux compteur nul si les tickets du compte ne se chargent pas", async () => {
  vi.mocked(fetch)
    .mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          ...auth.user,
          created_at: "2026-02-01",
          role: "client",
        }),
      ),
    )
    .mockResolvedValueOnce(new Response("{}", { status: 503 }));
  openPage("admin", "/admin/users/test");
  expect(await screen.findByText("Indisponible")).toBeVisible();
  expect(screen.queryByText("Aucun ticket associé")).toBeNull();
});
