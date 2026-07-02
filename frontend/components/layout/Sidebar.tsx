"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { useAuth } from "@/contexts/AuthContext";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard" },
  { href: "/profile", label: "Profile" },
  { href: "/leave", label: "Leave" },
  { href: "/attendance", label: "Attendance" },
  { href: "/payslips", label: "Payslips" },
  { href: "/documents", label: "Documents" },
];

export function Sidebar() {
  const pathname = usePathname();
  const { user } = useAuth();

  return (
    <aside className="hidden w-56 shrink-0 border-r border-neutral-200 bg-white sm:block">
      <nav className="flex flex-col gap-1 p-4">
        {NAV_ITEMS.map((item) => {
          const isActive = pathname?.startsWith(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`rounded-md px-3 py-2 text-sm font-medium transition-colors ${
                isActive ? "bg-primary-50 text-primary-700" : "text-neutral-600 hover:bg-neutral-100"
              }`}
            >
              {item.label}
            </Link>
          );
        })}

        {user?.role === "HR_ADMIN" && (
          <>
            <div className="mt-4 mb-1 px-3 text-xs font-semibold uppercase tracking-wide text-neutral-400">
              Admin
            </div>
            <Link
              href="/admin"
              className={`rounded-md px-3 py-2 text-sm font-medium transition-colors ${
                pathname === "/admin" ? "bg-primary-50 text-primary-700" : "text-neutral-600 hover:bg-neutral-100"
              }`}
            >
              Admin Console
            </Link>
            <Link
              href="/admin/employees"
              className={`rounded-md px-3 py-2 text-sm font-medium transition-colors ${
                pathname?.startsWith("/admin/employees") ? "bg-primary-50 text-primary-700" : "text-neutral-600 hover:bg-neutral-100"
              }`}
            >
              Employees
            </Link>
            <Link
              href="/admin/leave-policy"
              className={`rounded-md px-3 py-2 text-sm font-medium transition-colors ${
                pathname?.startsWith("/admin/leave-policy") ? "bg-primary-50 text-primary-700" : "text-neutral-600 hover:bg-neutral-100"
              }`}
            >
              Leave Policy
            </Link>
            <Link
              href="/admin/attendance-settings"
              className={`rounded-md px-3 py-2 text-sm font-medium transition-colors ${
                pathname?.startsWith("/admin/attendance-settings") ? "bg-primary-50 text-primary-700" : "text-neutral-600 hover:bg-neutral-100"
              }`}
            >
              Attendance Settings
            </Link>
            <Link
              href="/admin/payslips"
              className={`rounded-md px-3 py-2 text-sm font-medium transition-colors ${
                pathname?.startsWith("/admin/payslips") ? "bg-primary-50 text-primary-700" : "text-neutral-600 hover:bg-neutral-100"
              }`}
            >
              Payslips
            </Link>
            <Link
              href="/admin/documents"
              className={`rounded-md px-3 py-2 text-sm font-medium transition-colors ${
                pathname?.startsWith("/admin/documents") ? "bg-primary-50 text-primary-700" : "text-neutral-600 hover:bg-neutral-100"
              }`}
            >
              Documents
            </Link>
            <Link
              href="/admin/audit-log"
              className={`rounded-md px-3 py-2 text-sm font-medium transition-colors ${
                pathname?.startsWith("/admin/audit-log") ? "bg-primary-50 text-primary-700" : "text-neutral-600 hover:bg-neutral-100"
              }`}
            >
              Audit Log
            </Link>
          </>
        )}

        {(user?.role === "MANAGER" || user?.role === "HR_ADMIN") && (
          <>
            <Link
              href="/leave/approvals"
              className={`rounded-md px-3 py-2 text-sm font-medium transition-colors ${
                pathname?.startsWith("/leave/approvals") ? "bg-primary-50 text-primary-700" : "text-neutral-600 hover:bg-neutral-100"
              }`}
            >
              Leave Approvals
            </Link>
            <Link
              href="/attendance/exceptions"
              className={`rounded-md px-3 py-2 text-sm font-medium transition-colors ${
                pathname?.startsWith("/attendance/exceptions") ? "bg-primary-50 text-primary-700" : "text-neutral-600 hover:bg-neutral-100"
              }`}
            >
              Attendance Exceptions
            </Link>
          </>
        )}
      </nav>
    </aside>
  );
}
