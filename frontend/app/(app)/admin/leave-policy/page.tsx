"use client";

import { isAxiosError } from "axios";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";

import { createHoliday, createLeaveType, deleteHoliday, listHolidays, listLeaveTypes, updateLeaveType } from "@/lib/api/leave";

function LeaveTypesSection() {
  const queryClient = useQueryClient();
  const { data: leaveTypes, isLoading } = useQuery({ queryKey: ["admin-leave-types"], queryFn: listLeaveTypes });
  const [editing, setEditing] = useState<Record<string, { annual_quota: number; carry_forward_allowed: boolean }>>(
    {}
  );
  const [showNewForm, setShowNewForm] = useState(false);
  const [newName, setNewName] = useState("");
  const [newQuota, setNewQuota] = useState(12);
  const [error, setError] = useState<string | null>(null);

  async function handleSave(id: string) {
    const edits = editing[id];
    if (!edits) return;
    await updateLeaveType(id, edits);
    setEditing((prev) => {
      const next = { ...prev };
      delete next[id];
      return next;
    });
    await queryClient.invalidateQueries({ queryKey: ["admin-leave-types"] });
  }

  async function handleCreate(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await createLeaveType({ name: newName, annual_quota: newQuota, carry_forward_allowed: false });
      setNewName("");
      setNewQuota(12);
      setShowNewForm(false);
      await queryClient.invalidateQueries({ queryKey: ["admin-leave-types"] });
    } catch (err) {
      if (isAxiosError(err) && err.response?.status === 409) {
        setError("A leave type with this name already exists.");
      } else {
        setError("Could not create leave type.");
      }
    }
  }

  return (
    <section className="space-y-3">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold text-neutral-900">Leave Types</h2>
        <button
          type="button"
          onClick={() => setShowNewForm((v) => !v)}
          className="rounded-md border border-neutral-300 px-3 py-1.5 text-sm font-medium text-neutral-700 hover:bg-neutral-50"
        >
          {showNewForm ? "Cancel" : "New Leave Type"}
        </button>
      </div>

      {showNewForm && (
        <form onSubmit={handleCreate} className="flex items-end gap-3 rounded-lg border border-neutral-200 bg-white p-3">
          <div>
            <label className="mb-1 block text-xs font-medium text-neutral-500">Name</label>
            <input
              required
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              className="rounded-md border border-neutral-300 px-2 py-1.5 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-neutral-500">Annual quota</label>
            <input
              required
              type="number"
              min={0}
              value={newQuota}
              onChange={(e) => setNewQuota(Number(e.target.value))}
              className="w-24 rounded-md border border-neutral-300 px-2 py-1.5 text-sm"
            />
          </div>
          <button
            type="submit"
            className="rounded-md bg-primary-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-primary-700"
          >
            Create
          </button>
        </form>
      )}
      {error && <p className="text-sm text-status-rejected">{error}</p>}

      <div className="overflow-x-auto rounded-lg border border-neutral-200 bg-white">
        <table className="min-w-full text-sm">
          <thead className="bg-neutral-50 text-left text-xs font-medium uppercase tracking-wide text-neutral-500">
            <tr>
              <th className="px-4 py-2">Name</th>
              <th className="px-4 py-2">Annual quota</th>
              <th className="px-4 py-2">Carry forward</th>
              <th className="px-4 py-2" />
            </tr>
          </thead>
          <tbody className="divide-y divide-neutral-100">
            {isLoading && (
              <tr>
                <td colSpan={4} className="px-4 py-6 text-center text-neutral-500">
                  Loading…
                </td>
              </tr>
            )}
            {leaveTypes?.map((lt) => {
              const edits = editing[lt.id] ?? { annual_quota: lt.annual_quota, carry_forward_allowed: lt.carry_forward_allowed };
              const isDirty = !!editing[lt.id];
              return (
                <tr key={lt.id}>
                  <td className="px-4 py-2 font-medium text-neutral-900">{lt.name}</td>
                  <td className="px-4 py-2">
                    <input
                      type="number"
                      min={0}
                      value={edits.annual_quota}
                      onChange={(e) =>
                        setEditing((prev) => ({
                          ...prev,
                          [lt.id]: { ...edits, annual_quota: Number(e.target.value) },
                        }))
                      }
                      className="w-20 rounded-md border border-neutral-300 px-2 py-1 text-sm"
                    />
                  </td>
                  <td className="px-4 py-2">
                    <input
                      type="checkbox"
                      checked={edits.carry_forward_allowed}
                      onChange={(e) =>
                        setEditing((prev) => ({
                          ...prev,
                          [lt.id]: { ...edits, carry_forward_allowed: e.target.checked },
                        }))
                      }
                    />
                  </td>
                  <td className="px-4 py-2 text-right">
                    {isDirty && (
                      <button
                        type="button"
                        onClick={() => handleSave(lt.id)}
                        className="text-sm font-medium text-primary-600 hover:underline"
                      >
                        Save
                      </button>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}

function HolidaysSection() {
  const queryClient = useQueryClient();
  const { data: holidays, isLoading } = useQuery({ queryKey: ["admin-holidays"], queryFn: listHolidays });
  const [date, setDate] = useState("");
  const [name, setName] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function handleAdd(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await createHoliday(date, name);
      setDate("");
      setName("");
      await queryClient.invalidateQueries({ queryKey: ["admin-holidays"] });
    } catch (err) {
      if (isAxiosError(err) && err.response?.status === 409) {
        setError("A holiday is already configured for this date.");
      } else {
        setError("Could not add holiday.");
      }
    }
  }

  async function handleDelete(id: string) {
    await deleteHoliday(id);
    await queryClient.invalidateQueries({ queryKey: ["admin-holidays"] });
  }

  return (
    <section className="space-y-3">
      <h2 className="text-sm font-semibold text-neutral-900">Holiday Calendar</h2>
      <p className="text-xs text-neutral-500">
        Dates listed here are excluded from leave day-count calculations, alongside weekends.
      </p>

      <form onSubmit={handleAdd} className="flex items-end gap-3 rounded-lg border border-neutral-200 bg-white p-3">
        <div>
          <label className="mb-1 block text-xs font-medium text-neutral-500">Date</label>
          <input
            required
            type="date"
            value={date}
            onChange={(e) => setDate(e.target.value)}
            className="rounded-md border border-neutral-300 px-2 py-1.5 text-sm"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-medium text-neutral-500">Name</label>
          <input
            required
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="rounded-md border border-neutral-300 px-2 py-1.5 text-sm"
          />
        </div>
        <button
          type="submit"
          className="rounded-md bg-primary-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-primary-700"
        >
          Add
        </button>
      </form>
      {error && <p className="text-sm text-status-rejected">{error}</p>}

      <div className="overflow-x-auto rounded-lg border border-neutral-200 bg-white">
        <table className="min-w-full text-sm">
          <thead className="bg-neutral-50 text-left text-xs font-medium uppercase tracking-wide text-neutral-500">
            <tr>
              <th className="px-4 py-2">Date</th>
              <th className="px-4 py-2">Name</th>
              <th className="px-4 py-2" />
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
            {holidays?.map((h) => (
              <tr key={h.id}>
                <td className="px-4 py-2 text-neutral-600">{h.date}</td>
                <td className="px-4 py-2 font-medium text-neutral-900">{h.name}</td>
                <td className="px-4 py-2 text-right">
                  <button
                    type="button"
                    onClick={() => handleDelete(h.id)}
                    className="text-sm font-medium text-status-rejected hover:underline"
                  >
                    Remove
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

export default function LeavePolicyPage() {
  return (
    <div className="space-y-8">
      <h1 className="text-lg font-semibold text-neutral-900">Leave Policy</h1>
      <LeaveTypesSection />
      <HolidaysSection />
    </div>
  );
}
