"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useRef, useState } from "react";

import {
  deleteDocument,
  getDocumentDownloadUrl,
  listMyDocuments,
  uploadDocument,
} from "@/lib/api/documents";
import type { DocumentListItem } from "@/lib/types";

const ACCEPTED_TYPES = ["application/pdf", "image/jpeg", "image/png"];

function DocumentRow({ doc }: { doc: DocumentListItem }) {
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
      qc.invalidateQueries({ queryKey: ["my-documents"] });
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
      <td className="px-4 py-2 text-xs text-neutral-500">{date}</td>
      <td className="px-4 py-2 text-right space-x-3">
        <button
          type="button"
          onClick={handleDownload}
          disabled={busy}
          className="text-sm font-medium text-primary-600 hover:underline disabled:opacity-60"
        >
          Download
        </button>
        {doc.uploaded_by && (
          <button
            type="button"
            onClick={handleDelete}
            disabled={busy}
            className="text-sm font-medium text-red-500 hover:underline disabled:opacity-60"
          >
            Delete
          </button>
        )}
      </td>
    </tr>
  );
}

function UploadForm() {
  const [docType, setDocType] = useState("");
  const [error, setError] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);
  const qc = useQueryClient();

  const mutation = useMutation({
    mutationFn: async () => {
      const file = fileRef.current?.files?.[0];
      if (!file) throw new Error("Please select a file");
      if (!ACCEPTED_TYPES.includes(file.type))
        throw new Error("Only PDF, JPG, or PNG files are accepted");
      if (file.size > 5 * 1024 * 1024)
        throw new Error("File must be 5MB or smaller");
      if (!docType.trim()) throw new Error("Please enter a document type");
      return uploadDocument(file, docType.trim());
    },
    onSuccess: () => {
      setDocType("");
      if (fileRef.current) fileRef.current.value = "";
      setError(null);
      qc.invalidateQueries({ queryKey: ["my-documents"] });
    },
    onError: (e: Error) => setError(e.message),
  });

  return (
    <div className="rounded-lg border border-neutral-200 bg-white p-4 space-y-3">
      <h2 className="text-sm font-semibold text-neutral-700">Upload Document</h2>
      {error && <p className="text-xs text-red-600">{error}</p>}
      <div className="flex flex-col gap-2 sm:flex-row sm:items-end">
        <div className="flex-1">
          <label className="block text-xs font-medium text-neutral-500 mb-1">
            Document type
          </label>
          <input
            type="text"
            value={docType}
            onChange={(e) => setDocType(e.target.value)}
            placeholder="e.g. ID Proof, Offer Letter"
            className="w-full rounded-md border border-neutral-300 px-3 py-1.5 text-sm"
          />
        </div>
        <div className="flex-1">
          <label className="block text-xs font-medium text-neutral-500 mb-1">
            File (PDF, JPG, PNG — max 5MB)
          </label>
          <input
            ref={fileRef}
            type="file"
            accept=".pdf,.jpg,.jpeg,.png"
            className="min-w-full text-sm"
          />
        </div>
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

export default function DocumentsPage() {
  const { data, isLoading } = useQuery({
    queryKey: ["my-documents"],
    queryFn: listMyDocuments,
  });

  const myDocs =
    data?.filter(
      (d) => d.visibility === "PRIVATE" && d.uploaded_by
    ) ?? [];

  const orgDocs = data?.filter((d) => d.visibility === "ORG_WIDE") ?? [];

  const hrIssuedToMe =
    data?.filter(
      (d) =>
        d.visibility === "PRIVATE" &&
        d.employee_id !== null
    ) ?? [];

  return (
    <div className="space-y-6">
      <h1 className="text-lg font-semibold text-neutral-900">Documents</h1>

      <UploadForm />

      {isLoading && <p className="text-sm text-neutral-500">Loading…</p>}

      {!isLoading && (
        <>
          <Section title="My Uploads" docs={myDocs} emptyText="No documents uploaded yet." />
          <Section title="Organization Documents" docs={orgDocs} emptyText="No organization-wide documents." />
          {hrIssuedToMe.length > 0 && (
            <Section title="Documents Issued to Me" docs={hrIssuedToMe} emptyText="" />
          )}
        </>
      )}
    </div>
  );
}

function Section({
  title,
  docs,
  emptyText,
}: {
  title: string;
  docs: DocumentListItem[];
  emptyText: string;
}) {
  return (
    <section className="space-y-2">
      <h2 className="text-sm font-semibold text-neutral-700">{title}</h2>
      {docs.length === 0 ? (
        <p className="text-sm text-neutral-500">{emptyText}</p>
      ) : (
        <div className="overflow-x-auto rounded-lg border border-neutral-200 bg-white">
          <table className="min-w-full text-sm">
            <thead className="bg-neutral-50 text-left text-xs font-medium uppercase tracking-wide text-neutral-500">
              <tr>
                <th className="px-4 py-2">Type</th>
                <th className="px-4 py-2">Visibility</th>
                <th className="px-4 py-2">Date</th>
                <th className="px-4 py-2" />
              </tr>
            </thead>
            <tbody className="divide-y divide-neutral-100">
              {docs.map((d) => (
                <DocumentRow key={d.id} doc={d} />
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
