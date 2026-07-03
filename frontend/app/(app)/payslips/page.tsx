"use client";

import { useQuery } from "@tanstack/react-query";
import { useMemo, useState } from "react";

import { getDownloadUrl, listMyPayslips } from "@/lib/api/payslips";
import type { PayslipListItem } from "@/lib/types";

function formatCurrency(amount: number): string {
  return new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 }).format(amount);
}

function PayslipRow({ payslip }: { payslip: PayslipListItem }) {
  const [isDownloading, setIsDownloading] = useState(false);

  async function handleDownload() {
    setIsDownloading(true);
    try {
      const { url } = await getDownloadUrl(payslip.id);
      window.open(url, "_blank");
    } finally {
      setIsDownloading(false);
    }
  }

  return (
    <tr>
      <td className="px-4 py-2 text-neutral-600">{payslip.pay_period}</td>
      <td className="px-4 py-2 text-neutral-600">{formatCurrency(payslip.gross)}</td>
      <td className="px-4 py-2 text-neutral-600">({formatCurrency(payslip.deductions)})</td>
      <td className="px-4 py-2 font-medium text-neutral-900">{formatCurrency(payslip.net_pay)}</td>
      <td className="px-4 py-2 text-right">
        <button
          type="button"
          onClick={handleDownload}
          disabled={isDownloading}
          className="text-sm font-medium text-primary-600 hover:underline disabled:opacity-60"
        >
          {isDownloading ? "Loading…" : "Download PDF"}
        </button>
      </td>
    </tr>
  );
}

export default function PayslipsPage() {
  const [yearFilter, setYearFilter] = useState<number | undefined>(undefined);
  const { data, isLoading } = useQuery({
    queryKey: ["my-payslips", yearFilter],
    queryFn: () => listMyPayslips(yearFilter),
  });

  const groupedByYear = useMemo(() => {
    if (!data) return {};
    return data.reduce<Record<string, PayslipListItem[]>>((acc, p) => {
      const year = p.pay_period.slice(0, 4);
      (acc[year] ??= []).push(p);
      return acc;
    }, {});
  }, [data]);

  const years = Object.keys(groupedByYear).sort((a, b) => Number(b) - Number(a));

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-lg font-semibold text-neutral-900">Payslips</h1>
        <div>
          <label className="mr-2 text-xs font-medium text-neutral-500">Year</label>
          <select
            value={yearFilter ?? ""}
            onChange={(e) => setYearFilter(e.target.value ? Number(e.target.value) : undefined)}
            className="rounded-md border border-neutral-300 px-2 py-1 text-sm"
          >
            <option value="">All years</option>
            {[2026, 2025, 2024].map((y) => (
              <option key={y} value={y}>{y}</option>
            ))}
          </select>
        </div>
      </div>

      {isLoading && <p className="text-sm text-neutral-500">Loading…</p>}

      {!isLoading && years.length === 0 && (
        <p className="text-sm text-neutral-500">No payslips found.</p>
      )}

      {years.map((year) => (
        <section key={year} className="space-y-2">
          <h2 className="text-sm font-semibold text-neutral-700">{year}</h2>
          <div className="overflow-x-auto rounded-lg border border-neutral-200 bg-white">
            <table className="min-w-full text-sm">
              <thead className="bg-neutral-50 text-left text-xs font-medium uppercase tracking-wide text-neutral-500">
                <tr>
                  <th className="px-4 py-2">Period</th>
                  <th className="px-4 py-2">Gross</th>
                  <th className="px-4 py-2">Deductions</th>
                  <th className="px-4 py-2">Net pay</th>
                  <th className="px-4 py-2" />
                </tr>
              </thead>
              <tbody className="divide-y divide-neutral-100">
                {groupedByYear[year].map((p) => (
                  <PayslipRow key={p.id} payslip={p} />
                ))}
              </tbody>
            </table>
          </div>
        </section>
      ))}
    </div>
  );
}
