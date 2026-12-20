import type { AuthUserRole } from "@/types/auth";
export type NotificationType="ticket_created"|"ticket_assigned"|"ticket_reassigned"|"ticket_status_changed"|"ticket_message_received"|"ticket_internal_event"|"ticket_resolved"|"ticket_closed"|"ticket_reopened"|"attachment_added"|"critical_ticket";
export interface NotificationActor{public_id:string;first_name:string;last_name:string;role:AuthUserRole;}
export interface NotificationItem{public_id:string;notification_type:NotificationType;title:string;message:string;entity_type:string|null;entity_public_id:string|null;ticket_public_id:string|null;actor:NotificationActor|null;is_read:boolean;read_at:string|null;is_archived:boolean;created_at:string;}
export interface NotificationListResponse{items:NotificationItem[];page:number;page_size:number;total:number;total_pages:number;unread_count:number;}
export interface NotificationCountResponse{unread_count:number;total_count:number|null;}
export interface NotificationMarkReadResponse{public_id:string;is_read:boolean;read_at:string|null;}
export interface NotificationBulkResponse{updated_count:number;}
export interface NotificationQueryParams{page?:number;page_size?:number;is_read?:boolean;notification_type?:NotificationType;ticket_public_id?:string;include_archived?:boolean;sort_order?:"asc"|"desc";}
