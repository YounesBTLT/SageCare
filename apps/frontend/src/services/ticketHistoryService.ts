import { apiRequest } from "@/services/api-client";
import type { TicketHistoryListParams, TicketHistoryListResponse } from "@/types/ticketHistory";
function query(params: TicketHistoryListParams = {}) { const q = new URLSearchParams(); Object.entries(params).forEach(([key, value]) => value !== undefined && q.set(key, String(value))); return q.size ? `?${q}` : ""; }
export const ticketHistoryService = { list: (ticketId: string, params?: TicketHistoryListParams) => apiRequest<TicketHistoryListResponse>(`/tickets/${encodeURIComponent(ticketId)}/history${query(params)}`) };
