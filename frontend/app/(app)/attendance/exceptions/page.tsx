"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

import { useAuth } from "@/contexts/AuthContext";
import { decideRegularization, listExceptions } from "@/lib/api/attendance";
import type { AttendanceStatus } from "@/lib/types";

const STATUS_BADGE: Record<AttendanceStatus, string> = {
  PRESENT: "bg-status-approved-bg text-status-approved",
  LATE: "bg-status-pending-bg text-status-pending",
  HALF_DAY: "bg-status-pending-bg text-status-pending",
  ABSENT: "bg-status-rejected-bg text-status-rejected",
};

function todayIso(): string {
  return new Date().toISOString().slice(0, 10);
}

function monthStartIso(): string {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-01`;
}

export default function AttendanceExceptionsPage() {
  const { user, isLoading: authLoading } = useAuth();
  const router = useRouter();
  const queryClient = useQueryClient();
  const [decidingId, setDecidingId] = useState<string | null>(null);

  useEffect(() => {
    if (!authLoading && user && user.role !== "MANAGER" && user.role !== "HR_ADMIN") {
      router.replace("/403");
    }
  }, [authLoading, user, router]);

  const from = useMemo(monthStartIso, []);
  const to = useMemo(todayIso, []);

  const { data, isLoading } = useQuery({
    queryKey: ["attendance-exceptions", from, to],
    queryFn: () => listExceptions(from, to),
    enabled: user?.role === "MANAGER" || user?.role === "HR_ADMIN",
  });

  if (authLoading || (user?.role !== "MANAGER" && user?.role !== "HR_ADMIN")) {
    return null;
  }

  async function handleDecision(id: string, decision: "APPROVED" | "REJECTED") {
    setDecidingId(id);
    try {
      await decideRegularization(id, { decision });
      await queryClient.invalidateQueries({ queryKey: ["attendance-exceptions"] });
    } finally {
      setDecidingId(null);
    }
  }

  return (
    <div className="space-y-4">
      <h1 className="text-lg font-semibold text-neutral-900">Attendance Exceptions</h1>
      <p className="text-sm text-neutral-500">Late arrivals, half days, absences, and pending regularization requests this month.</p>

      <div className="overflow-x-auto rounded-lg border border-neutral-200 bg-white">
        <table className="min-w-full text-sm">
          <thead className="bg-neutral-50 text-left text-xs font-medium uppercase tracking-wide text-neutral-500">
            <tr>
              <th className="px-4 py-2">Employee</th>
              <th className="px-4 py-2">Date</th>
              <th className="px-4 py-2">Status</th>
              <th className="px-4 py-2">Regularization reason</th>
              <th className="px-4 py-2" />
            </tr>
          </thead>
          <tbody className="divide-y divide-neutral-100">
            {isLoading && (
              <tr>
                <td colSpan={5} className="px-4 py-6 text-center text-neutral-500">
                  Loading…
                </td>
              </tr>
            )}
            {!isLoading && data?.length === 0 && (
              <tr>
                <td colSpan={5} className="px-4 py-6 text-center text-neutral-500">
                  No exceptions this month.
                </td>
              </tr>
            )}
            {data?.map((record) => {
              const pending = record.regularization?.status === "PENDING" ? record.regularization : null;
              return (
                <tr key={`${record.employee.id}-${record.attendance.date}`}>
                  <td className="px-4 py-2 font-medium text-neutral-900">{record.employee.name}</td>
                  <td className="px-4 py-2 text-neutral-600">{record.attendance.date}</td>
                  <td className="px-4 py-2">
                    <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${STATUS_BADGE[record.attendance.status]}`}>
                      {record.attendance.status.replace("_", " ")}
                    </span>
                  </td>
                  <td className="px-4 py-2 text-neutral-600">{pending?.reason ?? "—"}</td>
                  <td className="px-4 py-2 text-right">
                    {pending && (
                      <div className="flex justify-end gap-3">
                        <button
                          type="button"
                          onClick={() => handleDecision(pending.id, "APPROVED")}
                          disabled={decidingId === pending.id}
                          className="text-sm font-medium text-status-approved hover:underline disabled:opacity-60"
                        >
                          Approve
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDecision(pending.id, "REJECTED")}
                          disabled={decidingId === pending.id}
                          className="text-sm font-medium text-status-rejected hover:underline disabled:opacity-60"
                        >
                          Reject
                        </button>
                      </div>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
