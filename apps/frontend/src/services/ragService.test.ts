import { beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "@/services/api-client";
import { ragErrorMessage } from "@/services/ragError";
import { ragService } from "@/services/ragService";

describe("ragService", () => {
  beforeEach(() => {
    sessionStorage.clear();
    localStorage.clear();
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ answer: "Réponse", sources: [] }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        }),
      ),
    );
  });

  it("envoie la bonne méthode, le bon payload et le Bearer token", async () => {
    sessionStorage.setItem("sagecare_access_token", "test-access-token");
    await ragService.query("Question Sage");
    const [url, init] = vi.mocked(fetch).mock.calls[0];
    expect(String(url)).toContain("/api/v1/rag/query");
    expect(init?.method).toBe("POST");
    expect(JSON.parse(String(init?.body))).toEqual({ question: "Question Sage" });
    expect(new Headers(init?.headers).get("Authorization")).toBe(
      "Bearer test-access-token",
    );
  });

  it.each([
    [401, "TOKEN_EXPIRED", "session a expiré"],
    [404, "NOT_FOUND", "assistant est introuvable"],
    [422, "INVALID_QUESTION", "Question invalide"],
    [429, "LLM_RATE_LIMITED", "limite de requêtes"],
    [503, "VECTOR_STORE_UNAVAILABLE", "base de connaissances"],
    [503, "LLM_TIMEOUT", "assistant IA"],
  ])("distingue l’erreur HTTP %s (%s)", (status, code, expected) => {
    expect(
      ragErrorMessage(new ApiError(status, code, "Question invalide")),
    ).toContain(expected);
  });
});
