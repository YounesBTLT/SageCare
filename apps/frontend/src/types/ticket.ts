export type TicketStatus = "nouveau" | "en_cours" | "en_attente" | "résolu" | "fermé";
export type TicketPriority = "basse" | "moyenne" | "haute" | "critique";

export interface TicketComment { id: number; author: string; role: "client" | "tech"; date: string; text: string }
export interface TicketHistoryItem { event: string; date: string; by: string; color: string }
export interface Ticket { id: string; title: string; product: string; category: string; priority: TicketPriority; status: TicketStatus; created: string; updated: string; client: string; tech: string | null; company: string; description: string; comments: TicketComment[] }

export type ApiTicketStatus="open"|"in_progress"|"waiting_client"|"resolved"|"closed"|"cancelled";
export type ApiTicketPriority="low"|"medium"|"high"|"critical";
export interface TicketUserSummary{public_id:string;first_name:string;last_name:string;role:"client"|"technician"|"admin";}
export interface TicketListItem{public_id:string;reference:string;title:string;status:ApiTicketStatus;priority:ApiTicketPriority;category:string|null;product:string|null;client:TicketUserSummary;assigned_technician:TicketUserSummary|null;created_at:string;updated_at:string;}
export interface TicketDetail extends TicketListItem{description:string;resolution_summary:string|null;resolved_at:string|null;closed_at:string|null;}
export interface TicketCreateRequest{title:string;description:string;category?:string|null;product?:string|null;}
export interface TicketUpdateRequest{title?:string;description?:string;category?:string|null;product?:string|null;priority?:ApiTicketPriority;resolution_summary?:string|null;}
export interface TicketListResponse{items:TicketListItem[];page:number;page_size:number;total:number;total_pages:number;}
export interface TicketQueryParams{page?:number;page_size?:number;status?:ApiTicketStatus;priority?:ApiTicketPriority;product?:string;assigned?:boolean;client_public_id?:string;technician_public_id?:string;search?:string;sort_by?:"created_at"|"updated_at"|"priority"|"status";sort_order?:"asc"|"desc";}
