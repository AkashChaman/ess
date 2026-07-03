"use client";

import { isAxiosError } from "axios";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";

import { createEmployee, deactivateEmployee, exportEmployeesCsv, listEmployees, updateEmployee } from "@/lib/api/employees";
import type { EmployeeAdminUpdateRequest, EmployeeCreateRequest, EmployeeListItem, EmployeeStatus } from "@/lib/types";

const STATUS_BADGE: Record<EmployeeStatus, string> = {
  ACTIVE: "bg-status-approved-bg text-status-approved",
  DEACTIVATED: "bg-status-rejected-bg text-status-rejected",
};

const EMPTY_FORM: EmployeeCreateRequest = {
  employee_code: "",
  name: "",
  email: "",
  role: "EMPLOYEE",
  designation: "",
  temporary_password: "",
};

function CreateEmployeeModal({ onClose }: { onClose: () => void }) {
  const queryClient = useQueryClient();
  const [form, setForm] = useState<EmployeeCreateRequest>(EMPTY_FORM);
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setIsSubmitting(true);
    setError(null);
    try {
      await createEmployee(form);
      await queryClient.invalidateQueries({ queryKey: ["admin-employees"] });
      onClose();
    } catch (err) {
      if (isAxiosError(err) && err.response?.status === 409) {
        setError("That email is already in use.");
      } else {
        setError("Could not create employee. Please check the form and try again.");
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div role="dialog" aria-modal="true" aria-labelledby="create-emp-title" className="fixed inset-0 z-10 flex items-center justify-center bg-black/30 px-4">
      <div className="w-full max-w-md rounded-lg bg-white p-6 shadow-lg">
        <h2 id="create-emp-title" className="mb-4 text-base font-semibold text-neutral-900">New Employee</h2>
        <form onSubmit={handleSubmit} className="space-y-3">
          <div>
            <label htmlFor="create-emp-code" className="mb-1 block text-xs font-medium text-neutral-500">Employee code</label>
            <input
              id="create-emp-code"
              required
              value={form.employee_code}
              onChange={(e) => setForm((f) => ({ ...f, employee_code: e.target.value }))}
              className="w-full rounded-md border border-neutral-300 px-2 py-1.5 text-sm"
              autoFocus
            />
          </div>
          <div>
            <label htmlFor="create-emp-name" className="mb-1 block text-xs font-medium text-neutral-500">Full name</label>
            <input
              id="create-emp-name"
              required
              value={form.name}
              onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
              className="w-full rounded-md border border-neutral-300 px-2 py-1.5 text-sm"
            />
          </div>
          <div>
            <label htmlFor="create-emp-email" className="mb-1 block text-xs font-medium text-neutral-500">Email</label>
            <input
              id="create-emp-email"
              required
              type="email"
              value={form.email}
              onChange={(e) => setForm((f) => ({ ...f, email: e.target.value }))}
              className="w-full rounded-md border border-neutral-300 px-2 py-1.5 text-sm"
            />
          </div>
          <div>
            <label htmlFor="create-emp-role" className="mb-1 block text-xs font-medium text-neutral-500">Role</label>
            <select
              id="create-emp-role"
              value={form.role}
              onChange={(e) => setForm((f) => ({ ...f, role: e.target.value as EmployeeCreateRequest["role"] }))}
              className="w-full rounded-md border border-neutral-300 px-2 py-1.5 text-sm"
            >
              <option value="EMPLOYEE">Employee</option>
              <option value="MANAGER">Manager</option>
              <option value="HR_ADMIN">HR Admin</option>
            </select>
          </div>
          <div>
            <label htmlFor="create-emp-designation" className="mb-1 block text-xs font-medium text-neutral-500">Designation</label>
            <input
              id="create-emp-designation"
              value={form.designation ?? ""}
              onChange={(e) => setForm((f) => ({ ...f, designation: e.target.value }))}
              className="w-full rounded-md border border-neutral-300 px-2 py-1.5 text-sm"
            />
          </div>
          <div>
            <label htmlFor="create-emp-pw" className="mb-1 block text-xs font-medium text-neutral-500">Temporary password</label>
            <input
              id="create-emp-pw"
              required
              type="password"
              value={form.temporary_password}
              onChange={(e) => setForm((f) => ({ ...f, temporary_password: e.target.value }))}
              className="w-full rounded-md border border-neutral-300 px-2 py-1.5 text-sm"
            />
          </div>

          {error && <p role="alert" className="text-sm text-status-rejected">{error}</p>}

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-md border border-neutral-300 px-3 py-1.5 text-sm font-medium text-neutral-700 hover:bg-neutral-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isSubmitting}
              className="rounded-md bg-primary-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-primary-700 disabled:opacity-60"
            >
              {isSubmitting ? "Creating…" : "Create"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

function EditEmployeeModal({ employee, onClose }: { employee: EmployeeListItem; onClose: () => void }) {
  const queryClient = useQueryClient();
  // The directory list response keeps rows lean (department as a display
  // name, no role/email-editing context beyond what's shown), so this form
  // covers the fields it actually exposes — name, designation, status —
  // rather than re-fetching a fuller record that no endpoint returns yet.
  const [form, setForm] = useState<EmployeeAdminUpdateRequest>({
    name: employee.name,
    designation: employee.designation ?? "",
  });
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setIsSubmitting(true);
    setError(null);
    try {
      await updateEmployee(employee.id, form);
      await queryClient.invalidateQueries({ queryKey: ["admin-employees"] });
      onClose();
    } catch {
      setError("Could not save changes. Please try again.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div role="dialog" aria-modal="true" aria-labelledby="edit-emp-title" className="fixed inset-0 z-10 flex items-center justify-center bg-black/30 px-4">
      <div className="w-full max-w-md rounded-lg bg-white p-6 shadow-lg">
        <h2 id="edit-emp-title" className="mb-4 text-base font-semibold text-neutral-900">Edit {employee.name}</h2>
        <form onSubmit={handleSubmit} className="space-y-3">
          <div>
            <label htmlFor="edit-emp-name" className="mb-1 block text-xs font-medium text-neutral-500">Name</label>
            <input
              id="edit-emp-name"
              required
              value={form.name ?? ""}
              onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
              className="w-full rounded-md border border-neutral-300 px-2 py-1.5 text-sm"
              autoFocus
            />
          </div>
          <div>
            <label htmlFor="edit-emp-designation" className="mb-1 block text-xs font-medium text-neutral-500">Designation</label>
            <input
              id="edit-emp-designation"
              value={form.designation ?? ""}
              onChange={(e) => setForm((f) => ({ ...f, designation: e.target.value }))}
              className="w-full rounded-md border border-neutral-300 px-2 py-1.5 text-sm"
            />
          </div>

          {error && <p role="alert" className="text-sm text-status-rejected">{error}</p>}

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-md border border-neutral-300 px-3 py-1.5 text-sm font-medium text-neutral-700 hover:bg-neutral-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isSubmitting}
              className="rounded-md bg-primary-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-primary-700 disabled:opacity-60"
            >
              {isSubmitting ? "Saving…" : "Save"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export default function AdminEmployeesPage() {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<EmployeeStatus | "">("");
  const [page, setPage] = useState(1);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [editingEmployee, setEditingEmployee] = useState<EmployeeListItem | null>(null);
  const [deactivatingId, setDeactivatingId] = useState<string | null>(null);
  const [isExporting, setIsExporting] = useState(false);

  const { data, isLoading } = useQuery({
    queryKey: ["admin-employees", search, statusFilter, page],
    queryFn: () =>
      listEmployees({
        search: search || undefined,
        status_filter: statusFilter || undefined,
        page,
        page_size: 20,
      }),
  });

  async function handleDeactivate(id: string) {
    setDeactivatingId(id);
    try {
      await deactivateEmployee(id);
      await queryClient.invalidateQueries({ queryKey: ["admin-employees"] });
    } finally {
      setDeactivatingId(null);
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-lg font-semibold text-neutral-900">Employee Directory</h1>
        <div className="flex items-center gap-2">
          <button
            type="button"
            disabled={isExporting}
            onClick={async () => {
              setIsExporting(true);
              try {
                await exportEmployeesCsv({
                  search: search || undefined,
                  status_filter: statusFilter || undefined,
                });
              } finally {
                setIsExporting(false);
              }
            }}
            className="rounded-md border border-neutral-300 px-3 py-1.5 text-sm font-medium text-neutral-700 hover:bg-neutral-50 disabled:opacity-60"
          >
            {isExporting ? "Exporting…" : "Export CSV"}
          </button>
          <button
            type="button"
            onClick={() => setShowCreateModal(true)}
            className="rounded-md bg-primary-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-primary-700"
          >
            New Employee
          </button>
        </div>
      </div>

      <div className="flex flex-wrap gap-3">
        <input
          placeholder="Search by name or email…"
          value={search}
          onChange={(e) => {
            setSearch(e.target.value);
            setPage(1);
          }}
          className="w-full rounded-md border border-neutral-300 px-3 py-1.5 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 sm:w-64"
        />
        <select
          value={statusFilter}
          onChange={(e) => {
            setStatusFilter(e.target.value as EmployeeStatus | "");
            setPage(1);
          }}
          className="rounded-md border border-neutral-300 px-3 py-1.5 text-sm"
        >
          <option value="">All statuses</option>
          <option value="ACTIVE">Active</option>
          <option value="DEACTIVATED">Deactivated</option>
        </select>
      </div>

      <div className="overflow-x-auto rounded-lg border border-neutral-200 bg-white">
        <table className="min-w-full text-sm">
          <thead className="bg-neutral-50 text-left text-xs font-medium uppercase tracking-wide text-neutral-500">
            <tr>
              <th className="px-4 py-2">Name</th>
              <th className="px-4 py-2">Email</th>
              <th className="px-4 py-2">Department</th>
              <th className="px-4 py-2">Designation</th>
              <th className="px-4 py-2">Status</th>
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
                  No employees found.
                </td>
              </tr>
            )}
            {data?.items.map((employee) => (
              <tr key={employee.id}>
                <td className="px-4 py-2 font-medium text-neutral-900">{employee.name}</td>
                <td className="px-4 py-2 text-neutral-600">{employee.email}</td>
                <td className="px-4 py-2 text-neutral-600">{employee.department ?? "—"}</td>
                <td className="px-4 py-2 text-neutral-600">{employee.designation ?? "—"}</td>
                <td className="px-4 py-2">
                  <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${STATUS_BADGE[employee.status]}`}>
                    {employee.status}
                  </span>
                </td>
                <td className="px-4 py-2 text-right">
                  <div className="flex justify-end gap-3">
                    <button
                      type="button"
                      onClick={() => setEditingEmployee(employee)}
                      className="text-sm font-medium text-primary-600 hover:underline"
                    >
                      Edit
                    </button>
                    {employee.status === "ACTIVE" && (
                      <button
                        type="button"
                        onClick={() => handleDeactivate(employee.id)}
                        disabled={deactivatingId === employee.id}
                        className="text-sm font-medium text-status-rejected hover:underline disabled:opacity-60"
                      >
                        {deactivatingId === employee.id ? "Deactivating…" : "Deactivate"}
                      </button>
                    )}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {data && data.total > data.page_size && (
        <div className="flex items-center justify-between text-sm text-neutral-600">
          <span>
            Page {data.page} of {Math.ceil(data.total / data.page_size)}
          </span>
          <div className="flex gap-2">
            <button
              type="button"
              disabled={page <= 1}
              onClick={() => setPage((p) => p - 1)}
              className="rounded-md border border-neutral-300 px-3 py-1 disabled:opacity-50"
            >
              Previous
            </button>
            <button
              type="button"
              disabled={page * data.page_size >= data.total}
              onClick={() => setPage((p) => p + 1)}
              className="rounded-md border border-neutral-300 px-3 py-1 disabled:opacity-50"
            >
              Next
            </button>
          </div>
        </div>
      )}

      {showCreateModal && <CreateEmployeeModal onClose={() => setShowCreateModal(false)} />}
      {editingEmployee && (
        <EditEmployeeModal employee={editingEmployee} onClose={() => setEditingEmployee(null)} />
      )}
    </div>
  );
}
