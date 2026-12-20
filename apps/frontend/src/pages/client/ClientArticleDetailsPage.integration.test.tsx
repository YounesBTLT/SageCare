import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ClientArticleDetailsPage } from "./ClientArticleDetailsPage";
import { ApiError } from "@/services/api-client";
import { sageArticleService } from "@/services/sageArticleService";

vi.mock("@/features/auth/auth-context", () => ({
  useAuth: () => ({ user: { role: "admin" } }),
}));
vi.mock("@/services/sageArticleService", () => ({
  sageArticleService: { getByUid: vi.fn() },
}));

const detail = {
  article_uid: "sage_kb_00101",
  probleme: "La gamme montant dans l'à propos",
  produit: "Sage 100",
  type_document: "erreur_solution",
  source_url: "https://fr-kb.sage.com/article",
  cause_probable: null,
  solution: "Exécuter les requêtes SQL.",
  etapes_resolution: "",
  mots_cles: "",
  question_possible: null,
  texte_rag: "Texte RAG",
  created_at: "2026-07-16T00:00:00Z",
  updated_at: "2026-07-16T00:00:00Z",
};

function renderDetail() {
  return render(
    <MemoryRouter initialEntries={["/admin/knowledge/sage_kb_00101"]}>
      <Routes>
        <Route path="/admin/knowledge/:articleId" element={<ClientArticleDetailsPage />} />
      </Routes>
    </MemoryRouter>,
  );
}

describe("détail d'un article Sage", () => {
  beforeEach(() => vi.clearAllMocks());

  it("lit articleId, affiche le détail et la source officielle", async () => {
    vi.mocked(sageArticleService.getByUid).mockResolvedValue(detail);
    renderDetail();
    expect(await screen.findByText("Exécuter les requêtes SQL.")).toBeInTheDocument();
    expect(sageArticleService.getByUid).toHaveBeenCalledWith("sage_kb_00101");
    expect(screen.getByRole("link", { name: /Source officielle Sage/ }))
      .toHaveAttribute("href", "https://fr-kb.sage.com/article");
  });

  it("présente un article absent comme une 404 contrôlée", async () => {
    vi.mocked(sageArticleService.getByUid)
      .mockRejectedValue(new ApiError(404, "SAGE_ARTICLE_NOT_FOUND", "Article Sage introuvable"));
    renderDetail();
    expect(await screen.findByText(/Cet article n’existe pas/)).toBeInTheDocument();
  });

  it("affiche une erreur serveur et Réessayer relance la requête", async () => {
    vi.mocked(sageArticleService.getByUid)
      .mockRejectedValueOnce(new ApiError(500, "INTERNAL_ERROR", "Erreur"))
      .mockResolvedValueOnce(detail);
    renderDetail();
    fireEvent.click(await screen.findByRole("button", { name: /Réessayer/ }));
    await waitFor(() => expect(sageArticleService.getByUid).toHaveBeenCalledTimes(2));
    expect(await screen.findByText("Exécuter les requêtes SQL.")).toBeInTheDocument();
  });
});
