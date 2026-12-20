import { apiBlobRequest, apiRequest } from "@/services/api-client";
import type { AttachmentVisibility,TicketAttachment,TicketAttachmentListResponse,TicketAttachmentQueryParams } from "@/types/ticketAttachment";
function query(params:TicketAttachmentQueryParams={}){const q=new URLSearchParams();Object.entries(params).forEach(([key,value])=>value!==undefined&&q.set(key,String(value)));return q.size?`?${q}`:"";}
const base=(ticketId:string)=>`/tickets/${encodeURIComponent(ticketId)}/attachments`;
export const ticketAttachmentService={
  list:(ticketId:string,params?:TicketAttachmentQueryParams)=>apiRequest<TicketAttachmentListResponse>(`${base(ticketId)}${query(params)}`),
  upload:(ticketId:string,file:File,visibility:AttachmentVisibility,messagePublicId?:string)=>{const body=new FormData();body.append("file",file);body.append("visibility",visibility);if(messagePublicId)body.append("message_public_id",messagePublicId);return apiRequest<TicketAttachment>(base(ticketId),{method:"POST",body});},
  download:(ticketId:string,attachmentId:string)=>apiBlobRequest(`${base(ticketId)}/${encodeURIComponent(attachmentId)}/download`),
  deactivate:(ticketId:string,attachmentId:string)=>apiRequest<void>(`${base(ticketId)}/${encodeURIComponent(attachmentId)}/deactivate`,{method:"POST"}),
};
export function filenameFromDisposition(value:string|null){if(!value)return null;const utf=value.match(/filename\*=UTF-8''([^;]+)/i);if(utf)try{return decodeURIComponent(utf[1])}catch{return null}const plain=value.match(/filename="?([^";]+)"?/i);return plain?.[1]||null;}
