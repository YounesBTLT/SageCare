import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { TechnicianProfilePage } from "./TechnicianProfilePage";

vi.mock("@/components/profile/UserProfileView", () => ({
  UserProfileView: ({ editable }: { editable?: boolean }) => (
    <div>{editable ? "profil modifiable" : "profil en lecture seule"}</div>
  ),
}));

describe("TechnicianProfilePage", () => {
  it("réutilise la vue de profil commune en mode modifiable", () => {
    render(<TechnicianProfilePage />);
    expect(screen.getByText("profil modifiable")).toBeInTheDocument();
  });
});
