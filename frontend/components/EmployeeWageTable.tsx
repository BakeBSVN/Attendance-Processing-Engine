"use client";

import React from "react";

type Props = {
  employees: string[];
  hourlyRates: Record<string, number>;
  onChange: (employee: string, value: number) => void;
  errors?: Record<string, string | null>;
};

function formatVnd(value: number | undefined): string {
  if (!Number.isFinite(value) || !value || value <= 0) {
    return "";
  }
  return `${Math.trunc(value).toLocaleString("vi-VN")}đ`;
}

function parseVndInput(raw: string): number {
  const digits = raw.replace(/\D/g, "");
  if (!digits) {
    return 0;
  }
  return Number.parseInt(digits, 10);
}

export function EmployeeWageTable({
  employees,
  hourlyRates,
  onChange,
  errors = {},
}: Props) {
  return (
    <div className="space-y-2">
      <h2 className="text-lg font-semibold text-gray-800">Employee Wages</h2>
      <div className="overflow-x-auto rounded-md border">
        <table className="min-w-full divide-y divide-gray-200 text-sm">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-4 py-2 text-left font-medium text-gray-700">
                Employee Name
              </th>
              <th className="px-4 py-2 text-left font-medium text-gray-700">
                Hourly Wage (VND)
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100 bg-white">
            {employees.map((name) => {
              const fieldError = errors?.[name] ?? null;
              return (
                <tr key={name}>
                  <td className="px-4 py-2 text-gray-800">{name}</td>
                  <td className="px-4 py-2">
                    <div className="flex flex-col">
                      <input
                        type="text"
                        inputMode="numeric"
                        value={formatVnd(hourlyRates[name])}
                        onChange={(e) => onChange(name, parseVndInput(e.target.value))}
                        className="w-40 rounded-md border border-gray-300 px-2 py-1 text-sm focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary"
                        placeholder="vd: 22.000đ"
                      />
                      {fieldError && (
                        <span className="mt-1 text-xs text-danger">{fieldError}</span>
                      )}
                    </div>
                  </td>
                </tr>
              );
            })}
            {employees.length === 0 && (
              <tr>
                <td
                  colSpan={2}
                  className="px-4 py-4 text-center text-sm text-gray-500"
                >
                  No employees detected yet. Please upload an attendance file.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

