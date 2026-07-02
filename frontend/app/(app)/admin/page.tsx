"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";

import { getDashboard, getAuditLog } from "@/lib/api/admin";
import type { AuditLogItem } from "@/lib/types";

function KPICard({ label, value, sub }: { label: string; value: string | number; sub?: string }) {
  return (
    <div className="rounded-lg border border-neutral-200 bg-white p-4">
      <p className="text-xs font-medium uppercase tracking-wide text-neutral-500">{label}</p>
      <p className="mt-1 text-2xl font-semibold text-neutral-900">{value}</p>
      {sub && <p className="mt-0.5 text-xs text-neutral-400">{sub}</p>}
    </div>
  );
}

function activityLabel(item: AuditLogItem): string {
  const map: Record<string, string> = {
    "employee.create": "Employee created",
    "employee.role_change": "Role changed",
    "employee.deactivate": "Employee deactivated",
    "payslip.bulk_upload": "Payslips published",
    "document.org_wide_publish": "Org-wide document published",
  };
  return map[item.action] ?? item.action;
}

export default function AdminDashboardPage() {
  const { data: kpis, isLoading: kpisLoading } = useQuery({
    queryKey: ["admin-dashboard"],
    queryFn: getDashboard,
  });

  const { data: auditPage, isLoading: auditLoading } = useQuery({
    queryKey: ["audit-log-recent"],
    queryFn: () => getAuditLog({ page: 1, page_size: 10 }),
  });

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-lg font-semibold text-neutral-900">Admin Dashboard</h1>
        <Link
          href="/admin/audit-log"
          className="text-sm font-medium text-primary-600 hover:underline"
        >
          View full audit log →
        </Link>
      </div>

      {kpisLoading && <p className="text-sm text-neutral-500">Loading…</p>}

      {kpis && (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
          <KPICard label="Total headcount" value={kpis.total_headcount} />
          <KPICard
            label="Active employees"
            value={kpis.active_count}
            sub={`${kpis.deactivated_count} deactivated`}
          />
          <KPICard
            label="Today's attendance"
            value={`${kpis.today_attendance_percentage}%`}
          />
          <KPICard label="Pending leave approvals" value={kpis.pending_leave_approvals} />
          <KPICard label="Pending regularizations" value={kpis.pending_regularizations} />
        </div>
      )}

      <section className="space-y-2">
        <h2 className="text-sm font-semibold text-neutral-700">Recent Activity</h2>
        {auditLoading && <p className="text-sm text-neutral-500">Loading…</p>}
        {!auditLoading && auditPage && auditPage.items.length === 0 && (
          <p className="text-sm text-neutral-500">No activity yet.</p>
        )}
        {auditPage && auditPage.items.length > 0 && (
          <div className="overflow-hidden rounded-lg border border-neutral-200 bg-white">
            <ul className="divide-y divide-neutral-100">
              {auditPage.items.map((item) => (
                <li key={item.id} className="flex items-start justify-between px-4 py-2.5">
                  <div className="min-w-0">
                    <p className="text-sm font-medium text-neutral-900">{activityLabel(item)}</p>
                    <p className="text-xs text-neutral-400 font-mono">
                      {item.entity} · {item.entity_id}
                    </p>
                  </div>
                  <time className="ml-4 shrink-0 text-xs text-neutral-400">
                    {new Date(item.timestamp).toLocaleDateString("en-IN", {
                      day: "numeric",
                      month: "short",
                      year: "numeric",
                    })}
                  </time>
                </li>
              ))}
            </ul>
          </div>
        )}
      </section>
    </div>
  );
}
