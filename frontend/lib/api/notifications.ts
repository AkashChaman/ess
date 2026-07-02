import { apiClient } from "@/lib/api-client";
import type { NotificationItem } from "@/lib/types";

export async function listNotifications(): Promise<NotificationItem[]> {
  const res = await apiClient.get<NotificationItem[]>("/notifications");
  return res.data;
}

export async function markRead(notificationId: string): Promise<NotificationItem> {
  const res = await apiClient.patch<NotificationItem>(`/notifications/${notificationId}/read`);
  return res.data;
}

export async function markAllRead(): Promise<void> {
  await apiClient.patch("/notifications/read-all");
}
