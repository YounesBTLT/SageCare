import type { AuthUserRole } from "@/types/auth";
export type TicketMessageType = "public" | "internal_note" | "system";
export interface TicketMessageAuthor { public_id: string; first_name: string; last_name: string; role: AuthUserRole; }
export interface TicketMessage { public_id: string; message_type: TicketMessageType; content: string; author: TicketMessageAuthor; is_edited: boolean; edited_at: string | null; created_at: string; updated_at: string; }
export interface TicketMessageCreateRequest { content: string; message_type: "public" | "internal_note"; }
export interface TicketMessageListResponse { items: TicketMessage[]; page: number; page_size: number; total: number; total_pages: number; }
export interface TicketMessageListParams { page?: number; page_size?: number; message_type?: TicketMessageType; sort_order?: "asc" | "desc"; }
