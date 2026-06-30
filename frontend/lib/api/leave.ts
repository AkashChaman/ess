import { apiClient } from "@/lib/api-client";
import type {
  CalendarEntry,
  Holiday,
  LeaveBalance,
  LeaveDecisionRequest,
  LeaveRequest,
  LeaveRequestCreateRequest,
  LeaveRequestListResponse,
  LeaveRequestStatus,
  LeaveType,
  LeaveTypeCreateRequest,
  LeaveTypeUpdateRequest,
} from "@/lib/types";

export async function getMyBalance(): Promise<LeaveBalance[]> {
  const res = await apiClient.get<LeaveBalance[]>("/leave/balance");
  return res.data;
}

export async function createLeaveRequest(body: LeaveRequestCreateRequest): Promise<LeaveRequest> {
  const res = await apiClient.post<LeaveRequest>("/leave/requests", body);
  return res.data;
}

export async function cancelLeaveRequest(id: string): Promise<void> {
  await apiClient.delete(`/leave/requests/${id}`);
}

export interface LeaveHistoryParams {
  status?: LeaveRequestStatus;
  year?: number;
  page?: number;
  page_size?: number;
}

export async function listMyLeaveRequests(params: LeaveHistoryParams): Promise<LeaveRequestListResponse> {
  const res = await apiClient.get<LeaveRequestListResponse>("/leave/requests", { params });
  return res.data;
}

export async function listPendingApprovals(page = 1, page_size = 20): Promise<LeaveRequestListResponse> {
  const res = await apiClient.get<LeaveRequestListResponse>("/leave/approvals", {
    params: { page, page_size },
  });
  return res.data;
}

export async function decideLeaveRequest(id: string, body: LeaveDecisionRequest): Promise<LeaveRequest> {
  const res = await apiClient.patch<LeaveRequest>(`/leave/requests/${id}/decision`, body);
  return res.data;
}

export async function getTeamCalendar(from: string, to: string): Promise<CalendarEntry[]> {
  const res = await apiClient.get<CalendarEntry[]>("/leave/calendar", { params: { from, to } });
  return res.data;
}

export async function listLeaveTypes(): Promise<LeaveType[]> {
  const res = await apiClient.get<LeaveType[]>("/admin/leave-types");
  return res.data;
}

export async function createLeaveType(body: LeaveTypeCreateRequest): Promise<LeaveType> {
  const res = await apiClient.post<LeaveType>("/admin/leave-types", body);
  return res.data;
}

export async function updateLeaveType(id: string, body: LeaveTypeUpdateRequest): Promise<LeaveType> {
  const res = await apiClient.patch<LeaveType>(`/admin/leave-types/${id}`, body);
  return res.data;
}

export async function listHolidays(): Promise<Holiday[]> {
  const res = await apiClient.get<Holiday[]>("/admin/holidays");
  return res.data;
}

export async function createHoliday(date: string, name: string): Promise<Holiday> {
  const res = await apiClient.post<Holiday>("/admin/holidays", { date, name });
  return res.data;
}

export async function deleteHoliday(id: string): Promise<void> {
  await apiClient.delete(`/admin/holidays/${id}`);
}
