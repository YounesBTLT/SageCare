import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ChatAssistant } from "@/components/chatbot/ChatAssistant";
import { SourceCard } from "@/components/chatbot/SourceCard";
import { ApiError } from "@/services/api-client";
import { ragService } from "@/services/ragService";

vi.mock("@/services/ragService", () => ({ ragService: { query: vi.fn() } }));
vi.mock("@/features/auth/auth-context", () => ({ useAuth: () => ({ user: { role: "technician" } }) }));

describe("sécurité et indisponibilité Gemini", () => {
  beforeEach(() => vi.clearAllMocks());

  it("présente une erreur 503 et conserve la question pour réessayer", async () => {
    vi.mocked(ragService.query).mockRejectedValue(
      new ApiError(503, "LLM_UNAVAILABLE", "détail fournisseur privé"),
    );
    render(<MemoryRouter><ChatAssistant /></MemoryRouter>);
    const field = screen.getByLabelText("Question pour l’assistant SageCare");
    fireEvent.change(field, { target: { value: "Comment réparer Sage ?" } });
    fireEvent.click(screen.getByLabelText("Envoyer la question"));
    expect(await screen.findByRole("alert")).toHaveTextContent("L’assistant IA est temporairement indisponible.");
    expect(screen.getByRole("button", { name: "Réessayer" })).toBeInTheDocument();
    expect(field).toHaveValue("Comment réparer Sage ?");
  });

  it("Réessayer relance une seule requête et affiche la réponse", async () => {
    vi.mocked(ragService.query)
      .mockRejectedValueOnce(new ApiError(503, "LLM_PROVIDER_OVERLOADED", "indisponible"))
      .mockResolvedValueOnce({
        answer: "Procédure vérifiée [S1]", sources: [], conversation_public_id: null,
        query_id: "retry-success", answer_status: "answered", created_at: "2026-08-24T10:00:00Z",
      });
    render(<MemoryRouter><ChatAssistant /></MemoryRouter>);
    const field = screen.getByLabelText("Question pour l’assistant SageCare");
    fireEvent.change(field, { target: { value: "Comment réparer Sage ?" } });
    fireEvent.click(screen.getByLabelText("Envoyer la question"));
    fireEvent.click(await screen.findByRole("button", { name: "Réessayer" }));
    expect(await screen.findByText("Procédure vérifiée [S1]")).toBeInTheDocument();
    await waitFor(() => expect(ragService.query).toHaveBeenCalledTimes(2));
  });

  it("refuse une URL de source non HTTP sans exécuter de contenu", () => {
    render(<SourceCard canOpenSource source={{
      source_id: "S1",
      article_uid: "a1",
      title: "<img src=x onerror=alert(1)>",
      produit: "Sage 100",
      source_url: "javascript:alert(1)",
      excerpt: "<script>alert(1)</script>",
    }} />);
    expect(screen.queryByRole("link")).not.toBeInTheDocument();
    expect(document.querySelector("script")).toBeNull();
    expect(document.querySelector("img")).toBeNull();
  });
});
