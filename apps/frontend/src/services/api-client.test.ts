import { describe, expect, it } from "vitest";
import { ApiError, userMessage } from "@/services/api-client";

describe("messages HTTP", () => {
  it.each([
    [401, "Votre session a expiré"],
    [403, "Vous n’avez pas l’autorisation"],
    [404, "La ressource demandée est introuvable"],
    [413, "dépasse la taille autorisée"],
    [415, "type de fichier n’est pas autorisé"],
    [429, "Trop de requêtes"],
    [503, "serveur est actuellement indisponible"],
  ])("différencie le statut %i", (status, expected) => {
    expect(userMessage(new ApiError(status, "TEST", "message"))).toContain(expected);
  });

  it("conserve le message métier d’un conflit", () => {
    expect(userMessage(new ApiError(409, "EMAIL_EXISTS", "Cet email existe déjà.")))
      .toBe("Cet email existe déjà.");
  });
});
