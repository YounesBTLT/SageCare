export interface CountPoint{name:string;value:number}
export interface TicketTrendPoint{date:string;created:number;resolved:number;closed:number}
export interface TechnicianWorkload{technician_public_id:string;technician_name:string;email:string;is_active:boolean;active_tickets:number;in_progress_tickets:number;critical_tickets:number;resolved_tickets:number}
export interface AdminDashboardKpis{total_users:number;active_users:number;total_clients:number;total_technicians:number;total_tickets:number;open_tickets:number;in_progress_tickets:number;waiting_client_tickets:number;resolved_tickets:number;closed_tickets:number;critical_tickets:number;unassigned_tickets:number;average_resolution_time_hours:number|null}
export interface AdminDashboardResponse{kpis:AdminDashboardKpis;status_distribution:CountPoint[];priority_distribution:CountPoint[];ticket_trend:TicketTrendPoint[];technician_workload:TechnicianWorkload[];generated_at:string}
