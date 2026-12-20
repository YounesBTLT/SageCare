import{apiRequest}from"@/services/api-client";import type{AuditLog,AuditLogList,AuditLogQuery}from"@/types/auditLog";
function query(params:AuditLogQuery={}){const value=new URLSearchParams();Object.entries(params).forEach(([key,item])=>item!==undefined&&item!==""&&value.set(key,String(item)));return value.size?`?${value}`:""}
export const auditLogService={list:(params?:AuditLogQuery)=>apiRequest<AuditLogList>(`/admin/audit-logs${query(params)}`),get:(id:string)=>apiRequest<AuditLog>(`/admin/audit-logs/${encodeURIComponent(id)}`)};
