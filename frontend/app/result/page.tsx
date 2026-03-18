"use client";

import React from "react";
import { useRouter } from "next/navigation";

import { DownloadButton } from "../../components/DownloadButton";
import { usePayroll } from "../../context/PayrollContext";

export default function ResultPage() {
  const router = useRouter();
  const { payrollResult } = usePayroll();

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">Payroll Result</h1>
      <p className="text-sm text-gray-600">
        Step 3 of 3 — Download your payroll Excel file or view past payrolls.
      </p>

      <div className="rounded-md bg-green-50 px-4 py-3 text-sm text-success">
        Payroll generated successfully.
      </div>

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:gap-4">
        <DownloadButton downloadUrl={payrollResult?.download_url ?? null} />
        <button
          type="button"
          onClick={() => router.push("/history")}
          className="rounded-md bg-primary px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-blue-700"
        >
          View Payroll History
        </button>
        <button
          type="button"
          onClick={() => router.push("/")}
          className="rounded-md border border-gray-300 px-4 py-2 text-sm font-semibold text-gray-700 hover:bg-gray-50"
        >
          Back to Upload
        </button>
      </div>
    </div>
  );
}

