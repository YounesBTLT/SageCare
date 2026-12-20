import { act, render, screen, waitFor } from "@testing-library/react";
import { StrictMode } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { NotificationProvider, useNotificationCount } from "./notification-context";
import { notificationService } from "@/services/notificationService";

let currentUser: { public_id: string } | null = null;

vi.mock("@/features/auth/auth-context", () => ({
  useAuth: () => ({ user: currentUser }),
}));
vi.mock("@/services/notificationService", () => ({
  notificationService: { count: vi.fn() },
}));

function Counter() {
  const { unreadCount, markOneReadLocally } = useNotificationCount();
  return <button onClick={markOneReadLocally}>{unreadCount}</button>;
}

describe("NotificationProvider sans temps réel", () => {
  beforeEach(() => {
    currentUser = null;
    vi.clearAllMocks();
    vi.mocked(notificationService.count).mockResolvedValue({ unread_count: 3 });
  });

  it("charge une seule fois après authentification, même avec StrictMode", async () => {
    currentUser = { public_id: "client-1" };
    render(<StrictMode><NotificationProvider><Counter /></NotificationProvider></StrictMode>);
    await waitFor(() => expect(screen.getByRole("button")).toHaveTextContent("3"));
    expect(notificationService.count).toHaveBeenCalledOnce();
  });

  it("ne lance aucun polling ou rechargement lors du focus", async () => {
    currentUser = { public_id: "client-1" };
    render(<NotificationProvider><Counter /></NotificationProvider>);
    await waitFor(() => expect(notificationService.count).toHaveBeenCalledOnce());
    window.dispatchEvent(new Event("focus"));
    await act(async () => { await Promise.resolve(); });
    expect(notificationService.count).toHaveBeenCalledOnce();
  });

  it("diminue immédiatement le badge sans nouvel appel API", async () => {
    currentUser = { public_id: "client-1" };
    render(<NotificationProvider><Counter /></NotificationProvider>);
    const counter = await screen.findByRole("button");
    await waitFor(() => expect(counter).toHaveTextContent("3"));
    counter.click();
    await waitFor(() => expect(counter).toHaveTextContent("2"));
    expect(notificationService.count).toHaveBeenCalledOnce();
  });

  it("nettoie à la déconnexion puis charge le nouvel utilisateur", async () => {
    currentUser = { public_id: "client-1" };
    const view = render(<NotificationProvider><Counter /></NotificationProvider>);
    await waitFor(() => expect(screen.getByRole("button")).toHaveTextContent("3"));

    currentUser = null;
    view.rerender(<NotificationProvider><Counter /></NotificationProvider>);
    await waitFor(() => expect(screen.getByRole("button")).toHaveTextContent("0"));

    vi.mocked(notificationService.count).mockResolvedValue({ unread_count: 7 });
    currentUser = { public_id: "client-2" };
    view.rerender(<NotificationProvider><Counter /></NotificationProvider>);
    await waitFor(() => expect(screen.getByRole("button")).toHaveTextContent("7"));
    expect(notificationService.count).toHaveBeenCalledTimes(2);
  });
});
