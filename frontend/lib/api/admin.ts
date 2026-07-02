import { apiClient } from "@/lib/api-client";
import type { AuditLogPage, DashboardKPIs } from "@/lib/types";

export async function getDashboard(): Promise<DashboardKPIs> {
  const res = await apiClient.get<DashboardKPIs>("/admin/dashboard");
  return res.data;
}

export async function getAuditLog(params: {
  entity?: string;
  date_from?: string;
  date_to?: string;
  page?: number;
  page_size?: number;
}): Promise<AuditLogPage> {
  const res = await apiClient.get<AuditLogPage>("/admin/audit-log", { params });
  return res.data;
}
