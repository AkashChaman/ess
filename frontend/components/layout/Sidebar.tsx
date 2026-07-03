"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect } from "react";

import { useAuth } from "@/contexts/AuthContext";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard" },
  { href: "/profile", label: "Profile" },
  { href: "/leave", label: "Leave" },
  { href: "/attendance", label: "Attendance" },
  { href: "/payslips", label: "Payslips" },
  { href: "/documents", label: "Documents" },
];

function NavLinks({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = usePathname();
  const { user } = useAuth();

  function linkClass(active: boolean) {
    return `block rounded-md px-3 py-2.5 text-sm font-medium transition-colors ${
      active ? "bg-primary-50 text-primary-700" : "text-neutral-600 hover:bg-neutral-100"
    }`;
  }

  return (
    <nav className="flex flex-col gap-1 p-4">
      {NAV_ITEMS.map((item) => (
        <Link
          key={item.href}
          href={item.href}
          onClick={onNavigate}
          className={linkClass(!!pathname?.startsWith(item.href))}
        >
          {item.label}
        </Link>
      ))}

      {user?.role === "HR_ADMIN" && (
        <>
          <div className="mt-4 mb-1 px-3 text-xs font-semibold uppercase tracking-wide text-neutral-400">
            Admin
          </div>
          {[
            { href: "/admin", label: "Admin Console", exact: true },
            { href: "/admin/employees", label: "Employees" },
            { href: "/admin/leave-policy", label: "Leave Policy" },
            { href: "/admin/attendance-settings", label: "Attendance Settings" },
            { href: "/admin/payslips", label: "Payslips" },
            { href: "/admin/documents", label: "Documents" },
            { href: "/admin/audit-log", label: "Audit Log" },
          ].map(({ href, label, exact }) => (
            <Link
              key={href}
              href={href}
              onClick={onNavigate}
              className={linkClass(exact ? pathname === href : !!pathname?.startsWith(href))}
            >
              {label}
            </Link>
          ))}
        </>
      )}

      {(user?.role === "MANAGER" || user?.role === "HR_ADMIN") && (
        <>
          {[
            { href: "/leave/approvals", label: "Leave Approvals" },
            { href: "/attendance/exceptions", label: "Attendance Exceptions" },
          ].map(({ href, label }) => (
            <Link
              key={href}
              href={href}
              onClick={onNavigate}
              className={linkClass(!!pathname?.startsWith(href))}
            >
              {label}
            </Link>
          ))}
        </>
      )}
    </nav>
  );
}

export function Sidebar() {
  return (
    <aside className="hidden w-56 shrink-0 border-r border-neutral-200 bg-white sm:block">
      <NavLinks />
    </aside>
  );
}

export function MobileDrawer({ open, onClose }: { open: boolean; onClose: () => void }) {
  // Close on Escape key
  useEffect(() => {
    if (!open) return;
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <>
      {/* Backdrop */}
      <div
        className="fixed inset-0 z-20 bg-black/40 sm:hidden"
        aria-hidden="true"
        onClick={onClose}
      />
      {/* Drawer panel */}
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Navigation menu"
        className="fixed inset-y-0 left-0 z-30 w-64 overflow-y-auto bg-white shadow-xl sm:hidden"
      >
        <div className="flex h-14 items-center justify-between border-b border-neutral-200 px-4">
          <span className="text-sm font-semibold text-neutral-900">ESS Portal</span>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close menu"
            className="rounded-md p-1.5 text-neutral-500 hover:bg-neutral-100"
          >
            <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor" className="h-5 w-5">
              <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
        <NavLinks onNavigate={onClose} />
      </div>
    </>
  );
}
