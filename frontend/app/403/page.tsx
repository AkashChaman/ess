import Link from "next/link";

export default function ForbiddenPage() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-2 bg-neutral-50 px-4 text-center">
      <h1 className="text-2xl font-semibold text-neutral-900">403 — Access denied</h1>
      <p className="text-sm text-neutral-500">You don&apos;t have permission to view this page.</p>
      <Link href="/dashboard" className="mt-4 text-sm text-primary-600 hover:underline">
        Back to dashboard
      </Link>
    </div>
  );
}
