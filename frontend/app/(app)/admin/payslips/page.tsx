"use client";

import { isAxiosError } from "axios";
import { useQueryClient } from "@tanstack/react-query";
import { useState, type ChangeEvent, type FormEvent } from "react";

import { bulkUploadPayslips } from "@/lib/api/payslips";
import type { BulkUploadRow } from "@/lib/types";

interface RowDraft {
  employee_id: string;
  gross: string;
  deductions: string;
  net_pay: string;
}

function emptyRow(): RowDraft {
  return { employee_id: "", gross: "", deductions: "", net_pay: "" };
}

function parseRows(drafts: RowDraft[]): BulkUploadRow[] | null {
  const rows: BulkUploadRow[] = [];
  for (const d of drafts) {
    const gross = parseFloat(d.gross);
    const deductions = parseFloat(d.deductions);
    const net_pay = parseFloat(d.net_pay);
    if (!d.employee_id || isNaN(gross) || isNaN(deductions) || isNaN(net_pay)) return null;
    rows.push({ employee_id: d.employee_id, gross, deductions, net_pay });
  }
  return rows;
}

function parseCsv(text: string): RowDraft[] {
  const lines = text.trim().split("\n");
  const data = lines[0]?.toLowerCase().includes("employee_id") ? lines.slice(1) : lines;
  return data
    .map((line) => {
      const [employee_id = "", gross = "", deductions = "", net_pay = ""] = line.split(",").map((s) => s.trim());
      return { employee_id, gross, deductions, net_pay };
    })
    .filter((r) => r.employee_id);
}

export default function AdminPayslipsPage() {
  const queryClient = useQueryClient();
  const [payPeriod, setPayPeriod] = useState("");
  const [rows, setRows] = useState<RowDraft[]>([emptyRow()]);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [validationErrors, setValidationErrors] = useState<string[]>([]);

  function handleCsvUpload(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (ev) => {
      const text = ev.target?.result as string;
      const parsed = parseCsv(text);
      if (parsed.length > 0) setRows(parsed);
    };
    reader.readAsText(file);
  }

  function updateRow(index: number, field: keyof RowDraft, value: string) {
    setRows((prev) => prev.map((r, i) => (i === index ? { ...r, [field]: value } : r)));
  }

  function addRow() {
    setRows((prev) => [...prev, emptyRow()]);
  }

  function removeRow(index: number) {
    setRows((prev) => prev.filter((_, i) => i !== index));
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    setValidationErrors([]);

    if (!payPeriod.match(/^\d{4}-\d{2}$/)) {
      setError("Pay period must be in YYYY-MM format (e.g. 2026-07).");
      return;
    }

    const parsed = parseRows(rows);
    if (!parsed) {
      setError("All fields are required for each row, and amounts must be valid numbers.");
      return;
    }

    setIsSubmitting(true);
    try {
      const result = await bulkUploadPayslips({ pay_period: payPeriod, rows: parsed });
      setSuccess(`Published ${result.created_count} payslip(s) for ${result.pay_period}.`);
      setRows([emptyRow()]);
      setPayPeriod("");
      await queryClient.invalidateQueries({ queryKey: ["my-payslips"] });
    } catch (err) {
      if (isAxiosError(err) && err.response?.status === 422) {
        const detail = err.response.data?.detail;
        const unknown = detail?.unknown_ids as string[] | undefined;
        if (unknown) {
          setValidationErrors(unknown.map((id: string) => `Unknown employee ID: ${id}`));
          setError("Some employee IDs could not be resolved. No payslips were created.");
        } else {
          setError("Validation failed. Check all fields and try again.");
        }
      } else if (isAxiosError(err) && err.response?.status === 409) {
        const detail = err.response.data?.detail;
        setError(detail?.message ?? "Payslips already exist for this pay period.");
      } else {
        setError("An unexpected error occurred. Please try again.");
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="space-y-4">
      <h1 className="text-lg font-semibold text-neutral-900">Payslip Bulk Upload</h1>
      <p className="text-sm text-neutral-500">
        Upload payslips for a pay period. All employee IDs must resolve before anything is published.
      </p>

      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="flex items-end gap-4">
          <div>
            <label className="mb-1 block text-xs font-medium text-neutral-500">Pay period (YYYY-MM)</label>
            <input
              required
              type="text"
              placeholder="2026-07"
              value={payPeriod}
              onChange={(e) => setPayPeriod(e.target.value)}
              className="rounded-md border border-neutral-300 px-2 py-1.5 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-neutral-500">Import CSV</label>
            <input
              type="file"
              accept=".csv,text/csv"
              onChange={handleCsvUpload}
              className="text-sm text-neutral-600"
            />
          </div>
        </div>

        <p className="text-xs text-neutral-400">CSV format: employee_id, gross, deductions, net_pay (header row optional)</p>

        <div className="overflow-x-auto rounded-lg border border-neutral-200 bg-white">
          <table className="min-w-full text-sm">
            <thead className="bg-neutral-50 text-left text-xs font-medium uppercase tracking-wide text-neutral-500">
              <tr>
                <th className="px-3 py-2">Employee ID</th>
                <th className="px-3 py-2">Gross (₹)</th>
                <th className="px-3 py-2">Deductions (₹)</th>
                <th className="px-3 py-2">Net pay (₹)</th>
                <th className="px-3 py-2" />
              </tr>
            </thead>
            <tbody className="divide-y divide-neutral-100">
              {rows.map((row, i) => (
                <tr key={i}>
                  <td className="px-3 py-1.5">
                    <input
                      required
                      value={row.employee_id}
                      onChange={(e) => updateRow(i, "employee_id", e.target.value)}
                      placeholder="emp_…"
                      className="w-full rounded border border-neutral-300 px-2 py-1 text-xs"
                    />
                  </td>
                  <td className="px-3 py-1.5">
                    <input
                      required
                      type="number"
                      min="0"
                      step="0.01"
                      value={row.gross}
                      onChange={(e) => updateRow(i, "gross", e.target.value)}
                      className="w-28 rounded border border-neutral-300 px-2 py-1 text-xs"
                    />
                  </td>
                  <td className="px-3 py-1.5">
                    <input
                      required
                      type="number"
                      min="0"
                      step="0.01"
                      value={row.deductions}
                      onChange={(e) => updateRow(i, "deductions", e.target.value)}
                      className="w-28 rounded border border-neutral-300 px-2 py-1 text-xs"
                    />
                  </td>
                  <td className="px-3 py-1.5">
                    <input
                      required
                      type="number"
                      min="0"
                      step="0.01"
                      value={row.net_pay}
                      onChange={(e) => updateRow(i, "net_pay", e.target.value)}
                      className="w-28 rounded border border-neutral-300 px-2 py-1 text-xs"
                    />
                  </td>
                  <td className="px-3 py-1.5">
                    {rows.length > 1 && (
                      <button
                        type="button"
                        onClick={() => removeRow(i)}
                        className="text-xs text-status-rejected hover:underline"
                      >
                        Remove
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <button
          type="button"
          onClick={addRow}
          className="rounded-md border border-neutral-300 px-3 py-1.5 text-sm font-medium text-neutral-700 hover:bg-neutral-50"
        >
          + Add row
        </button>

        {validationErrors.length > 0 && (
          <ul className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-status-rejected">
            {validationErrors.map((e, i) => <li key={i}>{e}</li>)}
          </ul>
        )}
        {error && <p className="text-sm text-status-rejected">{error}</p>}
        {success && <p className="text-sm text-status-approved">{success}</p>}

        <button
          type="submit"
          disabled={isSubmitting}
          className="rounded-md bg-primary-600 px-4 py-2 text-sm font-medium text-white hover:bg-primary-700 disabled:opacity-60"
        >
          {isSubmitting ? "Publishing…" : `Publish ${rows.length} payslip(s)`}
        </button>
      </form>
    </div>
  );
}
