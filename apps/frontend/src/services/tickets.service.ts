import type { Ticket } from "@/types/ticket";
export interface TicketQuery { search?: string; status?: string; priority?: string; page?: number }
export interface TicketsService { list(query?: TicketQuery): Promise<Ticket[]>; get(id: string): Promise<Ticket>; create(input: Omit<Ticket, "id" | "comments" | "created" | "updated">): Promise<Ticket> }
