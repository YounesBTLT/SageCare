import { ApiError } from "@/services/api-client";

export function ragErrorMessage(error: unknown): string {
  if (!(error instanceof ApiError)) {
    return "Une erreur inattendue est survenue.";
  }
  if (error.status === 401) {
    return "Votre session a expiré. Veuillez vous reconnecter.";
  }
  if (error.status === 404) {
    return "Le service de l’assistant est introuvable.";
  }
  if (error.status === 422 || error.status === 400) {
    return error.message || "La question envoyée n’est pas valide.";
  }
  if (error.status === 429 || error.code === "LLM_RATE_LIMITED") {
    return "La limite de requêtes de l’assistant a été atteinte. Réessayez plus tard.";
  }
  if (error.status === 503) {
    if (error.code.startsWith("VECTOR_")) {
      return "La base de connaissances est temporairement indisponible.";
    }
    if (error.code.startsWith("EMBEDDING_")) {
      return "Le moteur de recherche documentaire est temporairement indisponible.";
    }
    return "L’assistant IA est temporairement indisponible.";
  }
  if (error.code === "TIMEOUT") {
    return "L’assistant met trop de temps à répondre. Vous pouvez réessayer.";
  }
  if (error.code === "NETWORK_ERROR") {
    return "Impossible de joindre l’assistant. Vérifiez votre connexion puis réessayez.";
  }
  if (error.status >= 500) {
    return "Une erreur serveur est survenue.";
  }
  return error.message || "La requête n’a pas pu être traitée.";
}
