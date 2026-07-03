"use client";

import { isAxiosError } from "axios";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useMemo, useState, type FormEvent } from "react";

import { checkIn, checkOut, getMyAttendance, submitRegularization } from "@/lib/api/attendance";
import type { AttendanceRecord, AttendanceStatus } from "@/lib/types";

const STATUS_BADGE: Record<AttendanceStatus, string> = {
  PRESENT: "bg-status-approved-bg text-status-approved",
  LATE: "bg-status-pending-bg text-status-pending",
  HALF_DAY: "bg-status-pending-bg text-status-pending",
  ABSENT: "bg-status-rejected-bg text-status-rejected",
};

function todayIso(): string {
  return new Date().toISOString().slice(0, 10);
}

function currentMonth(): string {
  return todayIso().slice(0, 7);
}

function formatTime(iso: string | null): string {
  if (!iso) return "—";
  return new Date(iso).toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });
}

function CheckInOutCard({ today }: { today: AttendanceRecord | undefined }) {
  const queryClient = useQueryClient();
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function refresh() {
    await queryClient.invalidateQueries({ queryKey: ["my-attendance"] });
  }

  async function handleCheckIn() {
    setIsSubmitting(true);
    setError(null);
    try {
      await checkIn();
      await refresh();
    } catch {
      setError("Could not check in. Please try again.");
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleCheckOut() {
    setIsSubmitting(true);
    setError(null);
    try {
      await checkOut();
      await refresh();
    } catch {
      setError("Could not check out. Please try again.");
    } finally {
      setIsSubmitting(false);
    }
  }

  const hasCheckedIn = !!today?.check_in;
  const hasCheckedOut = !!today?.check_out;

  return (
    <div className="rounded-lg border border-neutral-200 bg-white p-6 text-center">
      <p className="text-xs font-medium uppercase tracking-wide text-neutral-400">Today</p>
      <p className="mt-1 text-sm text-neutral-600">
        In: {formatTime(today?.check_in ?? null)} &nbsp;·&nbsp; Out: {formatTime(today?.check_out ?? null)}
      </p>

      {!hasCheckedIn && (
        <button
          type="button"
          onClick={handleCheckIn}
          disabled={isSubmitting}
          className="mt-4 rounded-md bg-primary-600 px-6 py-3 text-base font-semibold text-white hover:bg-primary-700 disabled:opacity-60"
        >
          {isSubmitting ? "Checking in…" : "Check In"}
        </button>
      )}
      {hasCheckedIn && !hasCheckedOut && (
        <button
          type="button"
          onClick={handleCheckOut}
          disabled={isSubmitting}
          className="mt-4 rounded-md bg-primary-600 px-6 py-3 text-base font-semibold text-white hover:bg-primary-700 disabled:opacity-60"
        >
          {isSubmitting ? "Checking out…" : "Check Out"}
        </button>
      )}
      {hasCheckedIn && hasCheckedOut && (
        <p className="mt-4 text-sm font-medium text-status-approved">Attendance recorded for today.</p>
      )}

      {error && <p className="mt-2 text-sm text-status-rejected">{error}</p>}
    </div>
  );
}

function RegularizeForm({ attendance, onClose }: { attendance: AttendanceRecord; onClose: () => void }) {
  const queryClient = useQueryClient();
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setIsSubmitting(true);
    setError(null);
    try {
      await submitRegularization({ attendance_id: attendance.id, reason });
      await queryClient.invalidateQueries({ queryKey: ["my-attendance"] });
      onClose();
    } catch (err) {
      if (isAxiosError(err) && err.response?.status === 409) {
        setError("A regularization request already exists for this day.");
      } else {
        setError("Could not submit the request.");
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="mt-2 space-y-2 rounded-md border border-neutral-200 bg-neutral-50 p-3">
      <p className="text-xs font-medium text-neutral-600">Request regularization for {attendance.date}</p>
      <textarea
        required
        value={reason}
        onChange={(e) => setReason(e.target.value)}
        rows={2}
        placeholder="Reason"
        className="w-full rounded-md border border-neutral-300 px-2 py-1.5 text-sm"
      />
      {error && <p className="text-xs text-status-rejected">{error}</p>}
      <div className="flex gap-2">
        <button
          type="submit"
          disabled={isSubmitting}
          className="rounded-md bg-primary-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-primary-700 disabled:opacity-60"
        >
          {isSubmitting ? "Submitting…" : "Submit"}
        </button>
        <button
          type="button"
          onClick={onClose}
          className="rounded-md border border-neutral-300 px-3 py-1.5 text-xs font-medium text-neutral-700 hover:bg-neutral-100"
        >
          Cancel
        </button>
      </div>
    </form>
  );
}

function MonthlyCalendar({ days, summary }: { days: AttendanceRecord[]; summary: { present: number; absent: number; late: number; half_day: number } }) {
  const [regularizing, setRegularizing] = useState<string | null>(null);
  const flagStatuses: AttendanceStatus[] = ["LATE", "HALF_DAY", "ABSENT"];

  return (
    <div className="space-y-3">
      <div className="flex gap-4 text-sm text-neutral-600">
        <span>Present: {summary.present}</span>
        <span>Late: {summary.late}</span>
        <span>Half day: {summary.half_day}</span>
        <span>Absent: {summary.absent}</span>
      </div>

      <div className="overflow-x-auto rounded-lg border border-neutral-200 bg-white">
        <table className="min-w-full text-sm">
          <thead className="bg-neutral-50 text-left text-xs font-medium uppercase tracking-wide text-neutral-500">
            <tr>
              <th className="px-4 py-2">Date</th>
              <th className="px-4 py-2">In</th>
              <th className="px-4 py-2">Out</th>
              <th className="px-4 py-2">Status</th>
              <th className="px-4 py-2" />
            </tr>
          </thead>
          <tbody className="divide-y divide-neutral-100">
            {days.length === 0 && (
              <tr>
                <td colSpan={5} className="px-4 py-6 text-center text-neutral-500">
                  No attendance recorded this month.
                </td>
              </tr>
            )}
            {days.map((d) => (
              <tr key={d.id}>
                <td className="px-4 py-2 text-neutral-600">{d.date}</td>
                <td className="px-4 py-2 text-neutral-600">{formatTime(d.check_in)}</td>
                <td className="px-4 py-2 text-neutral-600">{formatTime(d.check_out)}</td>
                <td className="px-4 py-2">
                  <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${STATUS_BADGE[d.status]}`}>
                    {d.status.replace("_", " ")}
                  </span>
                </td>
                <td className="px-4 py-2 text-right">
                  {flagStatuses.includes(d.status) && d.status !== "ABSENT" && (
                    <button
                      type="button"
                      onClick={() => setRegularizing(regularizing === d.id ? null : d.id)}
                      className="text-xs font-medium text-primary-600 hover:underline"
                    >
                      Regularize
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {days
        .filter((d) => d.id === regularizing)
        .map((d) => <RegularizeForm key={d.id} attendance={d} onClose={() => setRegularizing(null)} />)}
    </div>
  );
}

export default function AttendancePage() {
  const month = useMemo(currentMonth, []);
  const { data, isLoading } = useQuery({
    queryKey: ["my-attendance", month],
    queryFn: () => getMyAttendance(month),
  });

  const today = data?.days.find((d) => d.date === todayIso());

  return (
    <div className="space-y-6">
      <h1 className="text-lg font-semibold text-neutral-900">Attendance</h1>

      <CheckInOutCard today={today} />

      {isLoading && <p className="text-sm text-neutral-500">Loading…</p>}
      {data && <MonthlyCalendar days={data.days} summary={data.summary} />}
    </div>
  );
}
