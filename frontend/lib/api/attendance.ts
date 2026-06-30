import { apiClient } from "@/lib/api-client";
import type {
  AttendanceMeResponse,
  AttendanceRecord,
  ExceptionRecord,
  RegularizationCreateRequest,
  RegularizationDecisionRequest,
  RegularizationRequest,
  ShiftConfig,
  ShiftConfigUpdateRequest,
} from "@/lib/types";

export async function checkIn(): Promise<AttendanceRecord> {
  const res = await apiClient.post<AttendanceRecord>("/attendance/check-in");
  return res.data;
}

export async function checkOut(): Promise<AttendanceRecord> {
  const res = await apiClient.post<AttendanceRecord>("/attendance/check-out");
  return res.data;
}

export async function getMyAttendance(month: string): Promise<AttendanceMeResponse> {
  const res = await apiClient.get<AttendanceMeResponse>("/attendance/me", { params: { month } });
  return res.data;
}

export async function submitRegularization(body: RegularizationCreateRequest): Promise<RegularizationRequest> {
  const res = await apiClient.post<RegularizationRequest>("/attendance/regularize", body);
  return res.data;
}

export async function listExceptions(
  from: string,
  to: string,
  employeeId?: string
): Promise<ExceptionRecord[]> {
  const res = await apiClient.get<ExceptionRecord[]>("/attendance/exceptions", {
    params: { from, to, employee_id: employeeId },
  });
  return res.data;
}

export async function decideRegularization(
  id: string,
  body: RegularizationDecisionRequest
): Promise<RegularizationRequest> {
  const res = await apiClient.patch<RegularizationRequest>(`/attendance/regularize/${id}/decision`, body);
  return res.data;
}

export async function getShiftConfig(): Promise<ShiftConfig> {
  const res = await apiClient.get<ShiftConfig>("/admin/attendance/shift-config");
  return res.data;
}

export async function updateShiftConfig(body: ShiftConfigUpdateRequest): Promise<ShiftConfig> {
  const res = await apiClient.patch<ShiftConfig>("/admin/attendance/shift-config", body);
  return res.data;
}
