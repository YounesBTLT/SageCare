import type { AuthUser } from "@/types/auth";
import type { ApiTicketStatus, TicketListItem } from "@/types/ticket";

export const canEditTicket = (u: AuthUser, t: TicketListItem) =>
  u.role === "client" &&
  t.client.public_id === u.public_id &&
  t.status === "open" &&
  !t.assigned_technician;
export const canTakeTicket = (u: AuthUser, t: TicketListItem) =>
  u.role === "technician" && !t.assigned_technician;
export const canChangeTicketPriority = (u: AuthUser, t: TicketListItem) =>
  u.role === "admin" ||
  (u.role === "technician" && t.assigned_technician?.public_id === u.public_id);
export const canAssignTicket = (u: AuthUser, _t: TicketListItem) =>
  u.role === "admin";
export const canChangePriority = canChangeTicketPriority;

export function transitions(u: AuthUser, t: TicketListItem): ApiTicketStatus[] {
  if (u.role === "client") {
    if (t.client.public_id !== u.public_id) return [];
    return t.status === "open"
      ? ["cancelled"]
      : t.status === "resolved"
        ? ["closed", "in_progress"]
        : [];
  }
  if (
    u.role === "technician" &&
    t.assigned_technician?.public_id !== u.public_id
  )
    return [];
  switch (t.status) {
    case "open":
    case "waiting_client":
      return u.role === "admin"
        ? ["in_progress", "cancelled"]
        : ["in_progress"];
    case "in_progress":
      return ["waiting_client", "resolved", "cancelled"];
    case "resolved":
      return ["in_progress", "closed"];
    default:
      return [];
  }
}
export function transitionLabel(from: ApiTicketStatus, to: ApiTicketStatus) {
  if (to === "in_progress")
    return from === "resolved"
      ? "Rouvrir"
      : from === "waiting_client"
        ? "Reprendre"
        : "Démarrer";
  return {
    open: "Ouvrir",
    resolved: "Résoudre",
    waiting_client: "Attendre le client",
    closed: "Clôturer",
    cancelled: "Annuler le ticket",
  }[to];
}
