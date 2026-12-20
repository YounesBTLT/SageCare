import type { AuthUserRole } from "@/types/auth";
import type { ApiTicketPriority, ApiTicketStatus } from "@/types/ticket";
import type { TicketHistoryEventType } from "@/types/ticketHistory";
export const ticketStatusLabels:Record<ApiTicketStatus,string>={open:"Ouvert",in_progress:"En cours",waiting_client:"En attente du client",resolved:"Résolu",closed:"Fermé",cancelled:"Annulé"};
export const ticketPriorityLabels:Record<ApiTicketPriority,string>={low:"Faible",medium:"Moyenne",high:"Haute",critical:"Critique"};
export const ticketRoleLabels:Record<AuthUserRole,string>={client:"Client",technician:"Technicien",admin:"Administrateur"};
const historyLabels:Record<TicketHistoryEventType,string>={created:"Ticket créé",updated:"Ticket modifié",assigned:"Ticket affecté",reassigned:"Ticket réaffecté",status_changed:"Statut modifié",priority_changed:"Priorité modifiée",resolved:"Ticket résolu",closed:"Ticket fermé",reopened:"Ticket réouvert",cancelled:"Ticket annulé",message_added:"Message ajouté",internal_note_added:"Note interne ajoutée",attachment_added:"Pièce jointe ajoutée",attachment_deactivated:"Pièce jointe désactivée"};
export const getTicketStatusLabel=(value:string)=>ticketStatusLabels[value as ApiTicketStatus]||value;
export const getTicketPriorityLabel=(value:string)=>ticketPriorityLabels[value as ApiTicketPriority]||value;
export const getTicketRoleLabel=(value:AuthUserRole)=>ticketRoleLabels[value]||value;
export const getTicketHistoryLabel=(value:TicketHistoryEventType)=>historyLabels[value]||value;
export function getTicketValueLabel(field:string|null,value:string|null|undefined){if(!value)return null;if(field==="status")return getTicketStatusLabel(value);if(field==="priority")return getTicketPriorityLabel(value);return value;}
