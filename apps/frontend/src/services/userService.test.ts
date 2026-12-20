import { beforeEach, describe, expect, it, vi } from "vitest";
import { userService } from "./userService";

describe("userService admin", () => {
  beforeEach(() => vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(
    JSON.stringify({ items: [], page: 1, page_size: 20, total: 0, total_pages: 0 }),
    { status: 200, headers: { "Content-Type": "application/json" } },
  ))));
  it("envoie pagination recherche et rôle au backend", async () => {
    await userService.getUsers({ page: 2, role: "technician", search: "Ada" });
    expect(String(vi.mocked(fetch).mock.calls[0][0])).toContain("/users?page=2&page_size=20&role=technician&search=Ada");
  });
  it("désactive via la route dédiée", async () => {
    await userService.deactivateUser("public id");
    const [url, init] = vi.mocked(fetch).mock.calls[0];
    expect(String(url)).toContain("/users/public%20id/deactivate");
    expect(init?.method).toBe("PATCH");
  });
  it("change le rôle sans identifiant interne", async () => {
    await userService.updateUserRole("uuid", "admin");
    expect(JSON.parse(String(vi.mocked(fetch).mock.calls[0][1]?.body))).toEqual({ role: "admin" });
  });
  it("conserve Client dans la création", async () => {
    await userService.createUser({ first_name: "Claire", last_name: "Client", email: "claire@example.com", password: "StrongPass123", role: "client" });
    expect(JSON.parse(String(vi.mocked(fetch).mock.calls[0][1]?.body)).role).toBe("client");
  });
  it("met à jour uniquement le profil courant", async () => {
    await userService.updateCurrentUser({ first_name: "Ada", last_name: "Lovelace", email: "ada@example.com" });
    const [url, init] = vi.mocked(fetch).mock.calls[0];
    expect(String(url)).toContain("/users/me");
    expect(JSON.parse(String(init?.body))).toEqual({ first_name: "Ada", last_name: "Lovelace", email: "ada@example.com" });
  });
});
