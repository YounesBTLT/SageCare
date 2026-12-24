import { act, render, screen, fireEvent } from "@testing-library/react";
import { vi, it, expect } from "vitest";
import { MemoryRouter } from "react-router";
import { actionLabel, reportAction } from "@/services/actionFeedback";
import { Feedback } from "./Feedback";
import { Topbar } from "../layout/Topbar";
import { toast } from "sonner";
import { ConfirmAction } from "./ConfirmAction";
vi.mock("sonner", () => ({
  Toaster: () => null,
  toast: { success: vi.fn(), error: vi.fn() },
}));
vi.mock("../layout/UserMenu", () => ({ UserMenu: () => null }));
vi.mock("@/features/notifications/notification-context", () => ({
  useNotificationCount: () => ({ unreadCount: 0 }),
}));
it("exclut les lectures, les sessions et les lectures automatiques des notifications", () => {
  expect(actionLabel("/tickets?search=foo")).toBeUndefined();
  expect(actionLabel("/auth/refresh", "POST")).toBeUndefined();
  expect(actionLabel("/notifications/id/read", "PATCH")).toBeUndefined();
  expect(actionLabel("/tickets/id/close", "POST")).toBe("Ticket fermé");
});
it("attend la dernière action et signale son échec", () => {
  render(<Feedback />);
  act(() => {
    reportAction("Ticket créé", "start");
    reportAction("Profil enregistré", "start");
    reportAction("Ticket créé", "success");
  });
  expect(screen.getByRole("progressbar")).toBeInTheDocument();
  expect(toast.success).toHaveBeenCalledTimes(1);
  act(() => reportAction("Profil enregistré", "error"));
  expect(screen.queryByRole("progressbar")).toBeNull();
  expect(toast.error).toHaveBeenCalledTimes(1);
});
it("active le filtre sans interrompre la rédaction", () => {
  render(
    <MemoryRouter>
      <Topbar role="client" onOpenMenu={vi.fn()} />
      <div className="tk-search">
        <input type="search" />
      </div>
      <textarea />
    </MemoryRouter>,
  );
  fireEvent.keyDown(document, { ctrlKey: true, key: "/" });
  expect(screen.getByRole("searchbox")).toHaveFocus();
  const field = screen.getByRole("textbox");
  field.focus();
  fireEvent.keyDown(field, { ctrlKey: true, key: "/" });
  expect(field).toHaveFocus();
});
it("préserve la possibilité de revenir sans confirmer", () => {
  const onConfirm = vi.fn(),
    onDismiss = vi.fn();
  Object.defineProperty(HTMLDialogElement.prototype, "showModal", {
    configurable: true,
    value: function () {
      this.open = true;
    },
  });
  Object.defineProperty(HTMLDialogElement.prototype, "close", {
    configurable: true,
    value: function () {
      this.open = false;
    },
  });
  render(
    <ConfirmAction
      title="Fermer ?"
      action="Confirmer"
      onConfirm={onConfirm}
      onDismiss={onDismiss}
    >
      Fin du traitement
    </ConfirmAction>,
  );
  fireEvent.click(screen.getByText("Retour"));
  expect(onDismiss).toHaveBeenCalledOnce();
  expect(onConfirm).not.toHaveBeenCalled();
});
