import{apiRequest}from"@/services/api-client";import type{AdminDashboardResponse}from"@/types/adminDashboard";
export const adminDashboardService={getAdminDashboard:(days=30)=>apiRequest<AdminDashboardResponse>(`/admin/dashboard?days=${Math.min(366,Math.max(1,days))}`)};
