import { describe,expect,it } from "vitest";import { safeSource,splitResolutionSteps } from "./ClientArticleDetailsPage";
describe("formatage du détail Sage",()=>{
  it("sépare seulement les lignes explicites",()=>expect(splitResolutionSteps("Étape 1\nÉtape 2")).toEqual(["Étape 1","Étape 2"]));
  it("conserve un texte libre comme une étape",()=>expect(splitResolutionSteps("Texte libre complet.")).toEqual(["Texte libre complet."]));
  it("tolère une valeur absente",()=>expect(splitResolutionSteps(null)).toEqual([]));
  it("accepte seulement les sources HTTP sécurisables",()=>{expect(safeSource("https://fr-kb.sage.com/a")).toBe("https://fr-kb.sage.com/a");expect(safeSource("javascript:alert(1)")).toBeNull();expect(safeSource("invalide")).toBeNull();});
});
