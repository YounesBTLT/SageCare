import { apiRequest } from "@/services/api-client";
import type { TicketMessage, TicketMessageCreateRequest, TicketMessageListParams, TicketMessageListResponse } from "@/types/ticketMessage";
function query(params: TicketMessageListParams = {}) { const q = new URLSearchParams(); Object.entries(params).forEach(([key, value]) => value !== undefined && q.set(key, String(value))); return q.size ? `?${q}` : ""; }
const base = (ticketId: string) => `/tickets/${encodeURIComponent(ticketId)}/messages`;
export const ticketMessageService = { list: (ticketId: string, params?: TicketMessageListParams) => apiRequest<TicketMessageListResponse>(`${base(ticketId)}${query(params)}`), get: (ticketId: string, messageId: string) => apiRequest<TicketMessage>(`${base(ticketId)}/${encodeURIComponent(messageId)}`), create: (ticketId: string, payload: TicketMessageCreateRequest) => apiRequest<TicketMessage>(base(ticketId), { method: "POST", body: JSON.stringify(payload) }) };
