import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { SourceCard } from "@/components/chatbot/SourceCard";
import { StructuredAnswer } from "@/components/chatbot/StructuredAnswer";

const source = {source_id:"S1",article_uid:"a1",title:"Report du résultat",produit:"Sage Comptabilité",source_url:"https://fr-kb.sage.com/a1",excerpt:"Extrait technique"};

describe("réponse et sources selon le rôle", () => {
  it("présente une source client synthétique sans URL ni extrait", () => {
    render(<SourceCard source={source} canOpenSource={false} />);
    expect(screen.getByText(/Report du résultat/)).toBeInTheDocument();
    expect(screen.getByText("Sage Comptabilité")).toBeInTheDocument();
    expect(screen.queryByText("Extrait technique")).not.toBeInTheDocument();
    expect(screen.queryByRole("link")).not.toBeInTheDocument();
  });

  it("conserve la source détaillée pour le technicien", () => {
    render(<SourceCard source={source} canOpenSource />);
    expect(screen.getByText("Extrait technique")).toBeInTheDocument();
    expect(screen.getByRole("link", {name:/Consulter la source/})).toHaveAttribute("href", source.source_url);
  });

  it("rend paragraphes, liste numérotée, puces et réponse longue sans troncature", () => {
    const longText = "Voici les vérifications :\n\n1. Première étape\n2. Deuxième étape\n\n- Point A\n- Point B\n\n" + "Réponse complète ".repeat(80);
    render(<StructuredAnswer text={longText} />);
    expect(screen.getAllByRole("list")).toHaveLength(2);
    expect(screen.getByText(/Réponse complète Réponse complète/)).toBeInTheDocument();
  });
});
