// Only explicit writes emit feedback. Never send bodies, identifiers or API errors to the UI channel.
const labels: Record<string, string> = {
  take: "Ticket pris en charge",
  assign: "Affectation enregistrée",
  priority: "Priorité modifiée",
  status: "Statut mis à jour",
  resolve: "Ticket résolu",
  close: "Ticket fermé",
  messages: "Message enregistré",
  attachments: "Fichier joint",
  password: "Mot de passe modifié",
};
export function actionLabel(path: string, method = "GET") {
  if (!["POST", "PUT", "DELETE", "PATCH"].includes(method.toUpperCase()))
    return;
  const route = path.split("?")[0];
  const [, area, id] = route.split("/");
  const last = route.split("/").pop()!;
  if (area === "tickets") {
    if (!id) return "Ticket créé";
    if (last === "deactivate") return "Pièce jointe désactivée";
    return labels[last] ?? "Ticket mis à jour";
  }
  if (area === "users")
    return !id
      ? "Compte créé"
      : id !== "me"
        ? "Compte mis à jour"
        : last === "password"
          ? labels.password
          : "Profil enregistré";
  if (route === "/admin/settings/ai") return "Configuration enregistrée";
  if (area === "notifications" && last !== "read")
    return "Notifications mises à jour";
}
export const actions = new EventTarget();
export function reportAction(
  label: string,
  phase: "start" | "success" | "error",
) {
  actions.dispatchEvent(
    new CustomEvent("action", { detail: { label, phase } }),
  );
}
