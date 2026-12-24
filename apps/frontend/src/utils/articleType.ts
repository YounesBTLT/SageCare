export const articleType = (value?: string | null) =>
  value === "erreur_solution"
    ? "Erreur et solution"
    : value?.replaceAll("_", " ") || "Document";
