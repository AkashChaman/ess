"use client";

import { isAxiosError } from "axios";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useMemo, useState, type FormEvent } from "react";

import {
  cancelLeaveRequest,
  createLeaveRequest,
  getMyBalance,
  getTeamCalendar,
  listMyLeaveRequests,
} from "@/lib/api/leave";
import type { LeaveRequestStatus } from "@/lib/types";

const STATUS_BADGE: Record<LeaveRequestStatus, string> = {
  PENDING: "bg-status-pending-bg text-status-pending",
  APPROVED: "bg-status-approved-bg text-status-approved",
  REJECTED: "bg-status-rejected-bg text-status-rejected",
};

function todayIso(): string {
  return new Date().toISOString().slice(0, 10);
}

function ApplyTab() {
  const queryClient = useQueryClient();
  const { data: balances } = useQuery({ queryKey: ["leave-balance"], queryFn: getMyBalance });
  const [leaveTypeId, setLeaveTypeId] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const selectedBalance = useMemo(
    () => balances?.find((b) => b.leave_type.id === leaveTypeId) ?? null,
    [balances, leaveTypeId]
  );

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setIsSubmitting(true);
    setError(null);
    setSuccess(null);
    try {
      const created = await createLeaveRequest({
        leave_type_id: leaveTypeId,
        start_date: startDate,
        end_date: endDate,
        reason,
      });
      setSuccess(`Request submitted for ${created.days_count} working day(s) — pending approval.`);
      setStartDate("");
      setEndDate("");
      setReason("");
      await queryClient.invalidateQueries({ queryKey: ["leave-balance"] });
      await queryClient.invalidateQueries({ queryKey: ["my-leave-requests"] });
    } catch (err) {
      if (isAxiosError(err) && err.response?.status === 409) {
        setError("This overlaps an existing pending or approved leave request.");
      } else if (isAxiosError(err) && err.response?.status === 422) {
        setError(err.response.data?.detail ?? "Requested days exceed your remaining balance.");
      } else {
        setError("Could not submit the request. Please check the form and try again.");
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="max-w-md space-y-3">
      <div>
        <label className="mb-1 block text-xs font-medium text-neutral-500">Leave type</label>
        <select
          required
          value={leaveTypeId}
          onChange={(e) => setLeaveTypeId(e.target.value)}
          className="w-full rounded-md border border-neutral-300 px-2 py-1.5 text-sm"
        >
          <option value="">Select…</option>
          {balances?.map((b) => (
            <option key={b.leave_type.id} value={b.leave_type.id}>
              {b.leave_type.name}
            </option>
          ))}
        </select>
        {selectedBalance && (
          <p className="mt-1 text-xs text-neutral-500">
            {selectedBalance.remaining} of {selectedBalance.allocated} day(s) remaining this year.
          </p>
        )}
      </div>
      <div className="grid grid-cols-2 gap-3">
        <div>
          <label className="mb-1 block text-xs font-medium text-neutral-500">Start date</label>
          <input
            required
            type="date"
            min={todayIso()}
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="w-full rounded-md border border-neutral-300 px-2 py-1.5 text-sm"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium text-neutral-500">End date</label>
          <input
            required
            type="date"
            min={startDate || todayIso()}
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            className="w-full rounded-md border border-neutral-300 px-2 py-1.5 text-sm"
          />
        </div>
      </div>
      <div>
        <label className="mb-1 block text-xs font-medium text-neutral-500">Reason</label>
        <textarea
          required
          value={reason}
          onChange={(e) => setReason(e.target.value)}
          rows={3}
          className="w-full rounded-md border border-neutral-300 px-2 py-1.5 text-sm"
        />
      </div>

      {error && <p className="text-sm text-status-rejected">{error}</p>}
      {success && <p className="text-sm text-status-approved">{success}</p>}

      <button
        type="submit"
        disabled={isSubmitting}
        className="rounded-md bg-primary-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-primary-700 disabled:opacity-60"
      >
        {isSubmitting ? "Submitting…" : "Apply"}
      </button>
    </form>
  );
}

function HistoryTab() {
  const queryClient = useQueryClient();
  const { data, isLoading } = useQuery({
    queryKey: ["my-leave-requests"],
    queryFn: () => listMyLeaveRequests({ page_size: 50 }),
  });
  const [cancellingId, setCancellingId] = useState<string | null>(null);

  async function handleCancel(id: string) {
    setCancellingId(id);
    try {
      await cancelLeaveRequest(id);
      await queryClient.invalidateQueries({ queryKey: ["my-leave-requests"] });
      await queryClient.invalidateQueries({ queryKey: ["leave-balance"] });
    } finally {
      setCancellingId(null);
    }
  }

  const today = todayIso();

  return (
    <div className="overflow-x-auto rounded-lg border border-neutral-200 bg-white">
      <table className="min-w-full text-sm">
        <thead className="bg-neutral-50 text-left text-xs font-medium uppercase tracking-wide text-neutral-500">
          <tr>
            <th className="px-4 py-2">Type</th>
            <th className="px-4 py-2">Dates</th>
            <th className="px-4 py-2">Days</th>
            <th className="px-4 py-2">Status</th>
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
          {!isLoading && data?.items.length === 0 && (
            <tr>
              <td colSpan={5} className="px-4 py-6 text-center text-neutral-500">
                No leave requests yet.
              </td>
            </tr>
          )}
          {data?.items.map((req) => {
            const cancellable = req.status === "PENDING" || (req.status === "APPROVED" && req.start_date > today);
            return (
              <tr key={req.id}>
                <td className="px-4 py-2 font-medium text-neutral-900">{req.leave_type.name}</td>
                <td className="px-4 py-2 text-neutral-600">
                  {req.start_date} – {req.end_date}
                </td>
                <td className="px-4 py-2 text-neutral-600">{req.days_count}</td>
                <td className="px-4 py-2">
                  <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${STATUS_BADGE[req.status]}`}>
                    {req.status}
                  </span>
                </td>
                <td className="px-4 py-2 text-right">
                  {cancellable && (
                    <button
                      type="button"
                      onClick={() => handleCancel(req.id)}
                      disabled={cancellingId === req.id}
                      className="text-sm font-medium text-status-rejected hover:underline disabled:opacity-60"
                    >
                      {cancellingId === req.id ? "Cancelling…" : "Cancel"}
                    </button>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

function addDays(iso: string, days: number): string {
  const d = new Date(iso);
  d.setDate(d.getDate() + days);
  return d.toISOString().slice(0, 10);
}

function TeamCalendarTab() {
  const [monthStart, setMonthStart] = useState(() => {
    const now = new Date();
    return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-01`;
  });
  const monthEnd = useMemo(() => {
    const d = new Date(monthStart);
    return addDays(`${d.getFullYear()}-${String(d.getMonth() + 2).padStart(2, "0")}-01`, -1);
  }, [monthStart]);

  const { data, isLoading } = useQuery({
    queryKey: ["team-calendar", monthStart, monthEnd],
    queryFn: () => getTeamCalendar(monthStart, monthEnd),
  });

  function shiftMonth(delta: number) {
    const d = new Date(monthStart);
    d.setMonth(d.getMonth() + delta);
    setMonthStart(`${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-01`);
  }

  return (
    <div className="space-y-3">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={() => shiftMonth(-1)}
          className="rounded-md border border-neutral-300 px-2 py-1 text-sm hover:bg-neutral-50"
        >
          ← Prev
        </button>
        <span className="text-sm font-medium text-neutral-700">
          {new Date(monthStart).toLocaleDateString(undefined, { month: "long", year: "numeric" })}
        </span>
        <button
          type="button"
          onClick={() => shiftMonth(1)}
          className="rounded-md border border-neutral-300 px-2 py-1 text-sm hover:bg-neutral-50"
        >
          Next →
        </button>
      </div>

      <div className="overflow-x-auto rounded-lg border border-neutral-200 bg-white">
        <table className="min-w-full text-sm">
          <thead className="bg-neutral-50 text-left text-xs font-medium uppercase tracking-wide text-neutral-500">
            <tr>
              <th className="px-4 py-2">Employee</th>
              <th className="px-4 py-2">Leave type</th>
              <th className="px-4 py-2">Dates</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-neutral-100">
            {isLoading && (
              <tr>
                <td colSpan={3} className="px-4 py-6 text-center text-neutral-500">
                  Loading…
                </td>
              </tr>
            )}
            {!isLoading && data?.length === 0 && (
              <tr>
                <td colSpan={3} className="px-4 py-6 text-center text-neutral-500">
                  No approved leave this month.
                </td>
              </tr>
            )}
            {data?.map((entry, i) => (
              <tr key={i}>
                <td className="px-4 py-2 font-medium text-neutral-900">{entry.employee.name}</td>
                <td className="px-4 py-2 text-neutral-600">{entry.leave_type}</td>
                <td className="px-4 py-2 text-neutral-600">
                  {entry.start_date} – {entry.end_date}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

const TABS = ["Apply", "History", "Team Calendar"] as const;
type Tab = (typeof TABS)[number];

export default function LeavePage() {
  const [tab, setTab] = useState<Tab>("Apply");

  return (
    <div className="space-y-4">
      <h1 className="text-lg font-semibold text-neutral-900">Leave</h1>

      <div className="flex gap-1 border-b border-neutral-200">
        {TABS.map((t) => (
          <button
            key={t}
            type="button"
            onClick={() => setTab(t)}
            className={`px-3 py-2 text-sm font-medium ${
              tab === t
                ? "border-b-2 border-primary-600 text-primary-700"
                : "text-neutral-500 hover:text-neutral-700"
            }`}
          >
            {t}
          </button>
        ))}
      </div>

      {tab === "Apply" && <ApplyTab />}
      {tab === "History" && <HistoryTab />}
      {tab === "Team Calendar" && <TeamCalendarTab />}
    </div>
  );
}
