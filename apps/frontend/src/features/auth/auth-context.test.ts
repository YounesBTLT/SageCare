import { describe, expect, it } from "vitest";
import { homeByRole } from "./auth-context";
describe("redirection par rôle",()=>{
  it("redirige le client",()=>expect(homeByRole.client).toBe("/client/dashboard"));
  it("redirige le technicien",()=>expect(homeByRole.technician).toBe("/technician/dashboard"));
  it("redirige l'administrateur",()=>expect(homeByRole.admin).toBe("/admin/dashboard"));
});
