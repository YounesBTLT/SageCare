export type AuditSeverity="INFO"|"WARNING"|"ERROR"|"CRITICAL";
export type AuditStatus="SUCCESS"|"FAILURE";
export interface AuditActor{public_id:string;first_name:string;last_name:string;email:string}
export interface AuditLog{public_id:string;created_at:string;actor_email:string|null;actor_role:string|null;action:string;resource_type:string;resource_id:string|null;description:string;status:AuditStatus;severity:AuditSeverity;metadata:Record<string,unknown>|null;ip_address:string|null;actor:AuditActor|null}
export interface AuditLogList{items:AuditLog[];page:number;page_size:number;total:number;total_pages:number}
export interface AuditLogQuery{page?:number;page_size?:number;search?:string;action?:string;resource_type?:string;severity?:AuditSeverity;status?:AuditStatus;date_from?:string;date_to?:string;sort_order?:"asc"|"desc"}
