import type{AuthUser}from"@/types/auth";import type{ApiTicketStatus,TicketDetail}from"@/types/ticket";
export const canEditTicket=(u:AuthUser,t:TicketDetail)=>u.role==="client"&&t.client.public_id===u.public_id&&t.status==="open"&&!t.assigned_technician;
export const canTakeTicket=(u:AuthUser,t:TicketDetail)=>u.role==="technician"&&!t.assigned_technician;
export const canChangeTicketPriority=(u:AuthUser,t:TicketDetail)=>u.role==="admin"||(u.role==="technician"&&t.assigned_technician?.public_id===u.public_id);
export const canAssignTicket=(u:AuthUser,_t:TicketDetail)=>u.role==="admin";
export const canChangePriority=canChangeTicketPriority;
export const transitions=(u:AuthUser,t:TicketDetail):ApiTicketStatus[]=>{if(u.role==="client")return t.status==="open"?["cancelled"]:t.status==="resolved"?["closed","in_progress"]:[];if(u.role==="technician"&&t.assigned_technician?.public_id!==u.public_id)return[];const map:Partial<Record<ApiTicketStatus,ApiTicketStatus[]>>={open:["in_progress","cancelled"],in_progress:["waiting_client","resolved","cancelled"],waiting_client:["in_progress","cancelled"],resolved:["in_progress","closed"]};return map[t.status]||[];};
