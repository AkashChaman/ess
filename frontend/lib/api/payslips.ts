import { apiClient } from "@/lib/api-client";
import type {
  BulkUploadRequest,
  BulkUploadResponse,
  DownloadResponse,
  PayslipListItem,
} from "@/lib/types";

export async function listMyPayslips(year?: number): Promise<PayslipListItem[]> {
  const res = await apiClient.get<PayslipListItem[]>("/payslips", {
    params: year !== undefined ? { year } : undefined,
  });
  return res.data;
}

export async function getDownloadUrl(payslipId: string): Promise<DownloadResponse> {
  const res = await apiClient.get<DownloadResponse>(`/payslips/${payslipId}/download`);
  return res.data;
}

export async function bulkUploadPayslips(body: BulkUploadRequest): Promise<BulkUploadResponse> {
  const res = await apiClient.post<BulkUploadResponse>("/admin/payslips/bulk-upload", body);
  return res.data;
}
