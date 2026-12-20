import { describe, expect, it } from "vitest";
import { navigationByRole } from "./navigation";

describe("navigation technicien", () => {
  it("contient un accès direct vers Mon profil", () => {
    expect(navigationByRole.technician).toEqual(expect.arrayContaining([
      expect.objectContaining({ label: "Mon profil", href: "/technician/profile" }),
    ]));
  });
});
