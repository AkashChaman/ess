"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useRef, useState } from "react";

import {
  deleteDocument,
  getDocumentDownloadUrl,
  listAdminDocuments,
  uploadDocument,
} from "@/lib/api/documents";
import type { DocumentListItem } from "@/lib/types";

const ACCEPTED_TYPES = ["application/pdf", "image/jpeg", "image/png"];

function AdminDocumentRow({ doc }: { doc: DocumentListItem }) {
  const [busy, setBusy] = useState(false);
  const qc = useQueryClient();

  async function handleDownload() {
    setBusy(true);
    try {
      const { url } = await getDocumentDownloadUrl(doc.id);
      window.open(url, "_blank");
    } finally {
      setBusy(false);
    }
  }

  async function handleDelete() {
    if (!confirm("Delete this document?")) return;
    setBusy(true);
    try {
      await deleteDocument(doc.id);
      qc.invalidateQueries({ queryKey: ["admin-documents"] });
    } finally {
      setBusy(false);
    }
  }

  const date = new Date(doc.created_at).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });

  return (
    <tr>
      <td className="px-4 py-2 font-medium text-neutral-900">{doc.type}</td>
      <td className="px-4 py-2">
        <span
          className={`inline-flex rounded-full px-2 py-0.5 text-xs font-medium ${
            doc.visibility === "ORG_WIDE"
              ? "bg-blue-100 text-blue-700"
              : "bg-neutral-100 text-neutral-600"
          }`}
        >
          {doc.visibility === "ORG_WIDE" ? "Org-wide" : "Private"}
        </span>
      </td>
      <td className="px-4 py-2 text-xs text-neutral-500 font-mono">
        {doc.employee_id ?? "—"}
      </td>
      <td className="px-4 py-2 text-xs text-neutral-400">{date}</td>
      <td className="px-4 py-2 text-right space-x-3">
        <button
          type="button"
          onClick={handleDownload}
          disabled={busy}
          className="text-sm font-medium text-primary-600 hover:underline disabled:opacity-60"
        >
          Download
        </button>
        <button
          type="button"
          onClick={handleDelete}
          disabled={busy}
          className="text-sm font-medium text-red-500 hover:underline disabled:opacity-60"
        >
          Delete
        </button>
      </td>
    </tr>
  );
}

function UploadForm({ onSuccess }: { onSuccess: () => void }) {
  const [docType, setDocType] = useState("");
  const [targetEmployee, setTargetEmployee] = useState("");
  const [error, setError] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  const mutation = useMutation({
    mutationFn: async () => {
      const file = fileRef.current?.files?.[0];
      if (!file) throw new Error("Please select a file");
      if (!ACCEPTED_TYPES.includes(file.type))
        throw new Error("Only PDF, JPG, or PNG files are accepted");
      if (file.size > 5 * 1024 * 1024)
        throw new Error("File must be 5MB or smaller");
      if (!docType.trim()) throw new Error("Please enter a document type");
      return uploadDocument(
        file,
        docType.trim(),
        targetEmployee.trim() || undefined
      );
    },
    onSuccess: () => {
      setDocType("");
      setTargetEmployee("");
      if (fileRef.current) fileRef.current.value = "";
      setError(null);
      onSuccess();
    },
    onError: (e: Error) => setError(e.message),
  });

  return (
    <div className="rounded-lg border border-neutral-200 bg-white p-4 space-y-3">
      <h2 className="text-sm font-semibold text-neutral-700">Upload Document</h2>
      <p className="text-xs text-neutral-500">
        Leave &quot;Employee ID&quot; blank to publish as an org-wide document visible to all employees.
      </p>
      {error && <p className="text-xs text-red-600">{error}</p>}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <div>
          <label className="block text-xs font-medium text-neutral-500 mb-1">
            Document type *
          </label>
          <input
            type="text"
            value={docType}
            onChange={(e) => setDocType(e.target.value)}
            placeholder="e.g. Offer Letter, Policy"
            className="w-full rounded-md border border-neutral-300 px-3 py-1.5 text-sm"
          />
        </div>
        <div>
          <label className="block text-xs font-medium text-neutral-500 mb-1">
            Employee ID (leave blank for org-wide)
          </label>
          <input
            type="text"
            value={targetEmployee}
            onChange={(e) => setTargetEmployee(e.target.value)}
            placeholder="emp_…"
            className="w-full rounded-md border border-neutral-300 px-3 py-1.5 text-sm font-mono"
          />
        </div>
        <div className="sm:col-span-2">
          <label className="block text-xs font-medium text-neutral-500 mb-1">
            File (PDF, JPG, PNG — max 5MB) *
          </label>
          <input
            ref={fileRef}
            type="file"
            accept=".pdf,.jpg,.jpeg,.png"
            className="min-w-full text-sm"
          />
        </div>
      </div>
      <div className="flex justify-end">
        <button
          type="button"
          onClick={() => mutation.mutate()}
          disabled={mutation.isPending}
          className="rounded-md bg-primary-600 px-4 py-1.5 text-sm font-medium text-white hover:bg-primary-700 disabled:opacity-60"
        >
          {mutation.isPending ? "Uploading…" : "Upload"}
        </button>
      </div>
    </div>
  );
}

export default function AdminDocumentsPage() {
  const [employeeFilter, setEmployeeFilter] = useState("");
  const qc = useQueryClient();

  const activeFilter = employeeFilter.trim() || undefined;

  const { data, isLoading } = useQuery({
    queryKey: ["admin-documents", activeFilter],
    queryFn: () => listAdminDocuments(activeFilter),
  });

  return (
    <div className="space-y-6">
      <h1 className="text-lg font-semibold text-neutral-900">Documents — Admin</h1>

      <UploadForm
        onSuccess={() => qc.invalidateQueries({ queryKey: ["admin-documents"] })}
      />

      <div className="flex flex-wrap items-center gap-3">
        <label className="text-xs font-medium text-neutral-500">
          Filter by Employee ID
        </label>
        <input
          type="text"
          value={employeeFilter}
          onChange={(e) => setEmployeeFilter(e.target.value)}
          placeholder="emp_…"
          className="w-full rounded-md border border-neutral-300 px-3 py-1 text-sm font-mono sm:w-64"
        />
        {employeeFilter && (
          <button
            type="button"
            onClick={() => setEmployeeFilter("")}
            className="text-xs text-neutral-400 hover:text-neutral-600"
          >
            Clear
          </button>
        )}
      </div>

      {isLoading && <p className="text-sm text-neutral-500">Loading…</p>}

      {!isLoading && (!data || data.length === 0) && (
        <p className="text-sm text-neutral-500">No documents found.</p>
      )}

      {!isLoading && data && data.length > 0 && (
        <div className="overflow-x-auto rounded-lg border border-neutral-200 bg-white">
          <table className="min-w-full text-sm">
            <thead className="bg-neutral-50 text-left text-xs font-medium uppercase tracking-wide text-neutral-500">
              <tr>
                <th className="px-4 py-2">Type</th>
                <th className="px-4 py-2">Visibility</th>
                <th className="px-4 py-2">Employee</th>
                <th className="px-4 py-2">Date</th>
                <th className="px-4 py-2" />
              </tr>
            </thead>
            <tbody className="divide-y divide-neutral-100">
              {data.map((d) => (
                <AdminDocumentRow key={d.id} doc={d} />
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
