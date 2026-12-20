import type { AuthUserRole } from "@/types/auth";
export type AttachmentVisibility = "public" | "internal";
export interface TicketAttachmentAuthor { public_id:string; first_name:string; last_name:string; role:AuthUserRole; }
export interface TicketAttachment { public_id:string; original_filename:string; mime_type:string; extension:string|null; size_bytes:number; visibility:AttachmentVisibility; uploaded_by:TicketAttachmentAuthor; message_public_id:string|null; created_at:string; }
export interface TicketAttachmentListResponse { items:TicketAttachment[]; page:number; page_size:number; total:number; total_pages:number; }
export interface TicketAttachmentQueryParams { page?:number; page_size?:number; visibility?:AttachmentVisibility; message_public_id?:string; sort_order?:"asc"|"desc"; }
