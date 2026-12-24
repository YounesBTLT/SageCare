import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";
import { ThemeButton, TicketState, Urgency } from "./Design";

afterEach(() => {
  document.documentElement.classList.remove("dark");
  localStorage.removeItem("sagecare.theme");
});

it("mémorise le choix de thème et indique le prochain mode", () => {
  render(<ThemeButton />);
  fireEvent.click(screen.getByRole("button", { name: "Activer le mode sombre" }));
  expect(document.documentElement).toHaveClass("dark");
  expect(localStorage.getItem("sagecare.theme")).toBe("dark");
  fireEvent.click(screen.getByRole("button", { name: "Activer le mode clair" }));
  expect(document.documentElement).not.toHaveClass("dark");
  expect(localStorage.getItem("sagecare.theme")).toBe("light");
});

it("affiche le statut et la priorité sans dépendre des couleurs", () => {
  render(<><TicketState status="waiting_client" /><Urgency priority="critical" /></>);
  expect(screen.getByText("En attente du client")).toBeVisible();
  expect(screen.getByText("Critique")).toBeVisible();
});
