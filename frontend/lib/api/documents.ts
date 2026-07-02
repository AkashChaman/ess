import { apiClient } from "@/lib/api-client";
import type { DocumentDownloadResponse, DocumentListItem } from "@/lib/types";

export async function listMyDocuments(): Promise<DocumentListItem[]> {
  const res = await apiClient.get<DocumentListItem[]>("/documents");
  return res.data;
}

export async function uploadDocument(
  file: File,
  type: string,
  employeeId?: string
): Promise<DocumentListItem> {
  const form = new FormData();
  form.append("file", file);
  form.append("type", type);
  if (employeeId) form.append("employee_id", employeeId);
  const res = await apiClient.post<DocumentListItem>("/documents", form);
  return res.data;
}

export async function getDocumentDownloadUrl(
  documentId: string
): Promise<DocumentDownloadResponse> {
  const res = await apiClient.get<DocumentDownloadResponse>(
    `/documents/${documentId}/download`
  );
  return res.data;
}

export async function deleteDocument(documentId: string): Promise<void> {
  await apiClient.delete(`/documents/${documentId}`);
}

export async function listAdminDocuments(
  employeeId?: string
): Promise<DocumentListItem[]> {
  const res = await apiClient.get<DocumentListItem[]>("/admin/documents", {
    params: employeeId ? { employee_id: employeeId } : undefined,
  });
  return res.data;
}
