"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { getAuditLog } from "@/lib/api/admin";
import type { AuditLogItem } from "@/lib/types";

const ENTITY_OPTIONS = ["", "Employee", "Payslip", "Document"];
const PAGE_SIZE = 20;

function actionLabel(action: string): string {
  const map: Record<string, string> = {
    "employee.create": "Employee Created",
    "employee.role_change": "Role Changed",
    "employee.deactivate": "Employee Deactivated",
    "payslip.bulk_upload": "Payslips Published",
    "document.org_wide_publish": "Org-wide Doc Published",
  };
  return map[action] ?? action;
}

function AuditRow({ item }: { item: AuditLogItem }) {
  const date = new Date(item.timestamp).toLocaleString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });

  return (
    <tr>
      <td className="px-4 py-2 text-xs text-neutral-400">{date}</td>
      <td className="px-4 py-2 text-sm font-medium text-neutral-900">{actionLabel(item.action)}</td>
      <td className="px-4 py-2 text-xs text-neutral-500">{item.entity}</td>
      <td className="px-4 py-2 text-xs font-mono text-neutral-500">{item.entity_id}</td>
      <td className="px-4 py-2 text-xs font-mono text-neutral-400">{item.actor_id}</td>
    </tr>
  );
}

export default function AuditLogPage() {
  const [entity, setEntity] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [page, setPage] = useState(1);

  const { data, isLoading } = useQuery({
    queryKey: ["audit-log", entity, dateFrom, dateTo, page],
    queryFn: () =>
      getAuditLog({
        entity: entity || undefined,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
        page,
        page_size: PAGE_SIZE,
      }),
  });

  const totalPages = data ? Math.ceil(data.total / PAGE_SIZE) : 1;

  function handleFilterChange() {
    setPage(1);
  }

  return (
    <div className="space-y-4">
      <h1 className="text-lg font-semibold text-neutral-900">Audit Log</h1>

      <div className="flex flex-wrap items-end gap-3">
        <div>
          <label className="block text-xs font-medium text-neutral-500 mb-1">Entity</label>
          <select
            value={entity}
            onChange={(e) => { setEntity(e.target.value); handleFilterChange(); }}
            className="rounded-md border border-neutral-300 px-2 py-1.5 text-sm"
          >
            {ENTITY_OPTIONS.map((e) => (
              <option key={e} value={e}>{e || "All entities"}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-xs font-medium text-neutral-500 mb-1">From</label>
          <input
            type="date"
            value={dateFrom}
            onChange={(e) => { setDateFrom(e.target.value); handleFilterChange(); }}
            className="rounded-md border border-neutral-300 px-2 py-1.5 text-sm"
          />
        </div>
        <div>
          <label className="block text-xs font-medium text-neutral-500 mb-1">To</label>
          <input
            type="date"
            value={dateTo}
            onChange={(e) => { setDateTo(e.target.value); handleFilterChange(); }}
            className="rounded-md border border-neutral-300 px-2 py-1.5 text-sm"
          />
        </div>
        {(entity || dateFrom || dateTo) && (
          <button
            type="button"
            onClick={() => { setEntity(""); setDateFrom(""); setDateTo(""); setPage(1); }}
            className="text-xs text-neutral-400 hover:text-neutral-600"
          >
            Clear filters
          </button>
        )}
      </div>

      {isLoading && <p className="text-sm text-neutral-500">Loading…</p>}

      {!isLoading && data && (
        <>
          <p className="text-xs text-neutral-400">{data.total} entries</p>
          <div className="overflow-x-auto rounded-lg border border-neutral-200 bg-white">
            <table className="min-w-full text-sm">
              <thead className="bg-neutral-50 text-left text-xs font-medium uppercase tracking-wide text-neutral-500">
                <tr>
                  <th className="px-4 py-2">Timestamp</th>
                  <th className="px-4 py-2">Action</th>
                  <th className="px-4 py-2">Entity</th>
                  <th className="px-4 py-2">Entity ID</th>
                  <th className="px-4 py-2">Actor ID</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-neutral-100">
                {data.items.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="px-4 py-6 text-center text-neutral-500">
                      No audit entries found.
                    </td>
                  </tr>
                ) : (
                  data.items.map((item) => <AuditRow key={item.id} item={item} />)
                )}
              </tbody>
            </table>
          </div>

          {totalPages > 1 && (
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                disabled={page === 1}
                className="rounded-md border border-neutral-300 px-3 py-1 text-sm disabled:opacity-40"
              >
                Previous
              </button>
              <span className="text-xs text-neutral-500">
                Page {page} of {totalPages}
              </span>
              <button
                type="button"
                onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                disabled={page === totalPages}
                className="rounded-md border border-neutral-300 px-3 py-1 text-sm disabled:opacity-40"
              >
                Next
              </button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
