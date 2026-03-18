"use client";

import React from "react";

import { PayrollHistoryEntry } from "../lib/api";

type Props = {
  items: PayrollHistoryEntry[];
};

export function PayrollHistoryTable({ items }: Props) {
  return (
    <div className="space-y-2">
      <h2 className="text-lg font-semibold text-gray-800">Payroll History</h2>
      <div className="overflow-x-auto rounded-md border">
        <table className="min-w-full divide-y divide-gray-200 text-sm">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-4 py-2 text-left font-medium text-gray-700">
                Date
              </th>
              <th className="px-4 py-2 text-left font-medium text-gray-700">
                File Name
              </th>
              <th className="px-4 py-2 text-left font-medium text-gray-700">
                Employees
              </th>
              <th className="px-4 py-2 text-left font-medium text-gray-700">
                Download
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100 bg-white">
            {items.map((entry) => (
              <tr key={`${entry.date}-${entry.file_name}`}>
                <td className="px-4 py-2 text-gray-800">{entry.date}</td>
                <td className="px-4 py-2 text-gray-800">{entry.file_name}</td>
                <td className="px-4 py-2 text-gray-800">
                  {entry.employees}
                </td>
                <td className="px-4 py-2">
                  <a
                    href={entry.download_url ?? entry.payroll_path ?? "#"}
                    className="rounded-md bg-primary px-3 py-1 text-xs font-semibold text-white shadow-sm hover:bg-blue-700"
                  >
                    Download
                  </a>
                </td>
              </tr>
            ))}
            {items.length === 0 && (
              <tr>
                <td
                  colSpan={4}
                  className="px-4 py-4 text-center text-sm text-gray-500"
                >
                  No payroll history yet.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

