import { apiClient } from "@/lib/api-client";
import type {
  EmployeeAdminUpdateRequest,
  EmployeeCreateRequest,
  EmployeeListResponse,
  EmployeeProfile,
  EmployeeStatus,
  PhotoUploadResponse,
  ProfileUpdateRequest,
} from "@/lib/types";

export async function getMyProfile(): Promise<EmployeeProfile> {
  const res = await apiClient.get<EmployeeProfile>("/employees/me");
  return res.data;
}

export async function updateMyProfile(body: ProfileUpdateRequest): Promise<EmployeeProfile> {
  const res = await apiClient.patch<EmployeeProfile>("/employees/me", body);
  return res.data;
}

export async function uploadMyPhoto(file: File): Promise<PhotoUploadResponse> {
  const formData = new FormData();
  formData.append("file", file);
  const res = await apiClient.post<PhotoUploadResponse>("/employees/me/photo", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return res.data;
}

export interface EmployeeListParams {
  search?: string;
  department_id?: string;
  designation?: string;
  status_filter?: EmployeeStatus;
  page?: number;
  page_size?: number;
}

export async function listEmployees(params: EmployeeListParams): Promise<EmployeeListResponse> {
  const res = await apiClient.get<EmployeeListResponse>("/admin/employees", { params });
  return res.data;
}

export async function createEmployee(body: EmployeeCreateRequest) {
  const res = await apiClient.post("/admin/employees", body);
  return res.data;
}

export async function updateEmployee(id: string, body: EmployeeAdminUpdateRequest) {
  const res = await apiClient.patch(`/admin/employees/${id}`, body);
  return res.data;
}

export async function deactivateEmployee(id: string) {
  const res = await apiClient.post(`/admin/employees/${id}/deactivate`);
  return res.data;
}

export async function exportEmployeesCsv(params: Omit<EmployeeListParams, "page" | "page_size">): Promise<void> {
  const res = await apiClient.get<Blob>("/admin/employees/export-csv", {
    params,
    responseType: "blob",
  });
  const url = URL.createObjectURL(res.data);
  const a = document.createElement("a");
  a.href = url;
  a.download = "employees.csv";
  a.click();
  URL.revokeObjectURL(url);
}
