import type { StatusPoint, TechnicianPoint, TrendPoint } from "@/types/statistics";
export interface StatisticsSnapshot { trend: TrendPoint[]; statuses: StatusPoint[]; technicians: TechnicianPoint[] }
export interface StatisticsService { get(period: string): Promise<StatisticsSnapshot> }
