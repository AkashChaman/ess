"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { useAuth } from "@/contexts/AuthContext";
import { decideLeaveRequest, listPendingApprovals } from "@/lib/api/leave";

export default function LeaveApprovalsPage() {
  const { user, isLoading: authLoading } = useAuth();
  const router = useRouter();
  const queryClient = useQueryClient();
  const [decidingId, setDecidingId] = useState<string | null>(null);

  useEffect(() => {
    if (!authLoading && user && user.role !== "MANAGER" && user.role !== "HR_ADMIN") {
      router.replace("/403");
    }
  }, [authLoading, user, router]);

  const { data, isLoading } = useQuery({
    queryKey: ["leave-approvals"],
    queryFn: () => listPendingApprovals(1, 50),
    enabled: user?.role === "MANAGER" || user?.role === "HR_ADMIN",
  });

  if (authLoading || (user?.role !== "MANAGER" && user?.role !== "HR_ADMIN")) {
    return null;
  }

  async function handleDecision(id: string, decision: "APPROVED" | "REJECTED") {
    setDecidingId(id);
    const previous = queryClient.getQueryData(["leave-approvals"]);
    queryClient.setQueryData(["leave-approvals"], (old: typeof data) =>
      old ? { ...old, items: old.items.filter((item) => item.id !== id) } : old
    );
    try {
      await decideLeaveRequest(id, { decision });
    } catch {
      queryClient.setQueryData(["leave-approvals"], previous);
    } finally {
      setDecidingId(null);
    }
  }

  return (
    <div className="space-y-4">
      <h1 className="text-lg font-semibold text-neutral-900">Leave Approvals</h1>

      <div className="overflow-x-auto rounded-lg border border-neutral-200 bg-white">
        <table className="min-w-full text-sm">
          <thead className="bg-neutral-50 text-left text-xs font-medium uppercase tracking-wide text-neutral-500">
            <tr>
              <th className="px-4 py-2">Employee</th>
              <th className="px-4 py-2">Type</th>
              <th className="px-4 py-2">Dates</th>
              <th className="px-4 py-2">Days</th>
              <th className="px-4 py-2">Reason</th>
              <th className="px-4 py-2" />
            </tr>
          </thead>
          <tbody className="divide-y divide-neutral-100">
            {isLoading && (
              <tr>
                <td colSpan={6} className="px-4 py-6 text-center text-neutral-500">
                  Loading…
                </td>
              </tr>
            )}
            {!isLoading && data?.items.length === 0 && (
              <tr>
                <td colSpan={6} className="px-4 py-6 text-center text-neutral-500">
                  No pending requests.
                </td>
              </tr>
            )}
            {data?.items.map((req) => (
              <tr key={req.id}>
                <td className="px-4 py-2 font-medium text-neutral-900">{req.employee.name}</td>
                <td className="px-4 py-2 text-neutral-600">{req.leave_type.name}</td>
                <td className="px-4 py-2 text-neutral-600">
                  {req.start_date} – {req.end_date}
                </td>
                <td className="px-4 py-2 text-neutral-600">{req.days_count}</td>
                <td className="px-4 py-2 text-neutral-600">{req.reason}</td>
                <td className="px-4 py-2 text-right">
                  <div className="flex justify-end gap-3">
                    <button
                      type="button"
                      onClick={() => handleDecision(req.id, "APPROVED")}
                      disabled={decidingId === req.id}
                      className="text-sm font-medium text-status-approved hover:underline disabled:opacity-60"
                    >
                      Approve
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDecision(req.id, "REJECTED")}
                      disabled={decidingId === req.id}
                      className="text-sm font-medium text-status-rejected hover:underline disabled:opacity-60"
                    >
                      Reject
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
