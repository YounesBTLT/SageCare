import React from "react";import { render, screen } from "@testing-library/react";import { MemoryRouter } from "react-router";import { describe,expect,it } from "vitest";import { SolutionsGrid } from "./SolutionsGrid";
const article={article_uid:"sage_kb_1",probleme:"Erreur d'index",produit:null,type_document:null,source_url:"https://example.test",created_at:"2026-07-16T00:00:00Z",updated_at:"2026-07-16T00:00:00Z"};
describe("SolutionsGrid",()=>{
  it("affiche les données réelles et les valeurs nulles",()=>{render(<MemoryRouter><SolutionsGrid articles={[article]}/></MemoryRouter>);expect(screen.getByText("Erreur d'index")).toBeInTheDocument();expect(screen.getByText("Produit non renseigné")).toBeInTheDocument();});
  it("utilise article_uid dans le lien",()=>{render(<MemoryRouter><SolutionsGrid articles={[article]}/></MemoryRouter>);expect(screen.getByRole("link",{name:/Lire/})).toHaveAttribute("href","/technician/knowledge/sage_kb_1");});
  it("utilise la route administrateur dans l'espace admin",()=>{render(<MemoryRouter initialEntries={["/admin/knowledge"]}><SolutionsGrid articles={[article]}/></MemoryRouter>);expect(screen.getByRole("link",{name:/Lire/})).toHaveAttribute("href","/admin/knowledge/sage_kb_1");});
  it("n'affiche aucun champ technique",()=>{const {container}=render(<MemoryRouter><SolutionsGrid articles={[article]}/></MemoryRouter>);expect(container).not.toHaveTextContent("texte_rag");expect(container).not.toHaveTextContent("content_hash");});
});
