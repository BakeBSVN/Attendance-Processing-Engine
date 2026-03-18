"use client";

import React, { useEffect, useState } from "react";

import { LoadingSpinner } from "../../components/LoadingSpinner";
import { PayrollHistoryTable } from "../../components/PayrollHistoryTable";
import { getPayrollHistory, PayrollHistoryEntry } from "../../lib/api";

export default function HistoryPage() {
  const [items, setItems] = useState<PayrollHistoryEntry[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const load = async () => {
      try {
        const res = await getPayrollHistory();
        setItems(res);
      } catch (e) {
        setError(
          e instanceof Error
            ? e.message
            : "Failed to load payroll history. Please try again.",
        );
      } finally {
        setIsLoading(false);
      }
    };
    void load();
  }, []);

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">Payroll History</h1>
      <p className="text-sm text-gray-600">
        View and download previous payroll runs.
      </p>

      {isLoading && <LoadingSpinner label="Loading payroll history..." />}
      {error && <p className="text-sm text-danger">{error}</p>}

      {!isLoading && !error && <PayrollHistoryTable items={items} />}
    </div>
  );
}

