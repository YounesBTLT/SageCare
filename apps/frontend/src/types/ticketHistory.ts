import type { AuthUserRole } from "@/types/auth";
export type TicketHistoryEventType = "created" | "updated" | "assigned" | "reassigned" | "status_changed" | "priority_changed" | "resolved" | "closed" | "reopened" | "cancelled" | "message_added" | "internal_note_added" | "attachment_added" | "attachment_deactivated";
export interface TicketHistoryActor { public_id: string; first_name: string; last_name: string; role: AuthUserRole; }
export interface TicketHistoryItem { public_id: string; event_type: TicketHistoryEventType; field_name: string | null; old_value?: string | null; new_value: string | null; metadata?: Record<string, unknown> | null; is_public?: boolean; actor: TicketHistoryActor | null; created_at: string; }
export interface TicketHistoryListResponse { items: TicketHistoryItem[]; page: number; page_size: number; total: number; total_pages: number; }
export interface TicketHistoryListParams { page?: number; page_size?: number; event_type?: TicketHistoryEventType; public_only?: boolean; sort_order?: "asc" | "desc"; }
