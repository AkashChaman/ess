"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState, type FormEvent } from "react";

import { getShiftConfig, updateShiftConfig } from "@/lib/api/attendance";

export default function AttendanceSettingsPage() {
  const queryClient = useQueryClient();
  const { data, isLoading } = useQuery({ queryKey: ["shift-config"], queryFn: getShiftConfig });

  const [shiftStart, setShiftStart] = useState("");
  const [lateThreshold, setLateThreshold] = useState(15);
  const [halfDayThreshold, setHalfDayThreshold] = useState(4);
  const [isSaving, setIsSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    if (data) {
      setShiftStart(data.shift_start);
      setLateThreshold(data.late_threshold_minutes);
      setHalfDayThreshold(data.half_day_threshold_hours);
    }
  }, [data]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setIsSaving(true);
    setSaved(false);
    try {
      await updateShiftConfig({
        shift_start: shiftStart,
        late_threshold_minutes: lateThreshold,
        half_day_threshold_hours: halfDayThreshold,
      });
      await queryClient.invalidateQueries({ queryKey: ["shift-config"] });
      setSaved(true);
    } finally {
      setIsSaving(false);
    }
  }

  return (
    <div className="space-y-4">
      <h1 className="text-lg font-semibold text-neutral-900">Attendance Settings</h1>
      <p className="text-sm text-neutral-500">
        Configure the organization-wide shift start time and the thresholds used to mark employees late or half-day.
      </p>

      {isLoading && <p className="text-sm text-neutral-500">Loading…</p>}

      {!isLoading && (
        <form onSubmit={handleSubmit} className="max-w-sm space-y-3 rounded-lg border border-neutral-200 bg-white p-4">
          <div>
            <label className="mb-1 block text-xs font-medium text-neutral-500">Shift start time</label>
            <input
              required
              type="time"
              value={shiftStart}
              onChange={(e) => setShiftStart(e.target.value)}
              className="w-full rounded-md border border-neutral-300 px-2 py-1.5 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-neutral-500">Late threshold (minutes after shift start)</label>
            <input
              required
              type="number"
              min={0}
              value={lateThreshold}
              onChange={(e) => setLateThreshold(Number(e.target.value))}
              className="w-full rounded-md border border-neutral-300 px-2 py-1.5 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-neutral-500">Half-day threshold (hours worked)</label>
            <input
              required
              type="number"
              min={0}
              value={halfDayThreshold}
              onChange={(e) => setHalfDayThreshold(Number(e.target.value))}
              className="w-full rounded-md border border-neutral-300 px-2 py-1.5 text-sm"
            />
          </div>

          {saved && <p className="text-sm text-status-approved">Saved.</p>}

          <button
            type="submit"
            disabled={isSaving}
            className="rounded-md bg-primary-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-primary-700 disabled:opacity-60"
          >
            {isSaving ? "Saving…" : "Save"}
          </button>
        </form>
      )}
    </div>
  );
}
