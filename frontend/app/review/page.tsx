"use client";

import React, { useMemo, useState } from "react";
import { useRouter } from "next/navigation";

import { AttendanceIssuesTable } from "../../components/AttendanceIssuesTable";
import { EmployeeWageTable } from "../../components/EmployeeWageTable";
import { LoadingSpinner } from "../../components/LoadingSpinner";
import { usePayroll } from "../../context/PayrollContext";
import { generatePayroll } from "../../lib/api";

export default function ReviewPage() {
  const router = useRouter();
  const {
    attendanceFileId,
    employees,
    employeeHourlyRates,
    setEmployeeHourlyRates,
    holidayMultipliers,
    setHolidayMultipliers,
    employeeAdvances,
    setEmployeeAdvances,
    issues,
    setPayrollResult,
  } = usePayroll();

  const [errors, setErrors] = useState<Record<string, string | null>>({});
  const [isGenerating, setIsGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const hasEmployees = employees.length > 0 && attendanceFileId;

  const isFormValid = useMemo(
    () =>
      employees.length > 0 &&
      employees.every((e) => {
        const value = employeeHourlyRates[e];
        return Number.isFinite(value) && value > 0;
      }),
    [employees, employeeHourlyRates],
  );

  const handleRateChange = (employee: string, value: number) => {
    setEmployeeHourlyRates({
      ...employeeHourlyRates,
      [employee]: value,
    });
    setErrors({
      ...errors,
      [employee]: null,
    });
  };

  const validateBeforeGenerate = () => {
    const newErrors: Record<string, string | null> = {};
    for (const emp of employees) {
      const value = employeeHourlyRates[emp];
      if (!Number.isFinite(value) || value <= 0) {
        newErrors[emp] = "Hourly wage must be a number greater than 0.";
      }
    }
    setErrors(newErrors);
    return Object.values(newErrors).every((v) => v === null);
  };

  const handleGeneratePayroll = async () => {
    if (!attendanceFileId) {
      setError("Missing attendance file. Please upload again.");
      return;
    }
    if (!validateBeforeGenerate()) {
      setError("Please fill in a valid hourly wage for every employee.");
      return;
    }
    setError(null);
    setIsGenerating(true);
    try {
      const res = await generatePayroll({
        attendance_file_id: attendanceFileId,
        hourly_rates: employeeHourlyRates,
        holiday_multipliers: holidayMultipliers,
        advances: employeeAdvances,
      });
      setPayrollResult({
        filename: res.filename,
        download_url: res.download_url,
      });
      router.push("/result");
    } catch (e) {
      setError(
        e instanceof Error
          ? e.message
          : "Failed to generate payroll. Please try again.",
      );
    } finally {
      setIsGenerating(false);
    }
  };

  if (!hasEmployees) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-bold text-gray-900">Review Employees</h1>
        <p className="text-sm text-gray-600">
          No attendance data found. Please start by uploading an attendance
          Excel file.
        </p>
        <button
          type="button"
          onClick={() => router.push("/")}
          className="rounded-md bg-primary px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-blue-700"
        >
          Back to Upload
        </button>
      </div>
    );
  }

  const holidayEntries = Object.entries(holidayMultipliers).sort(
    (left, right) => Number(left[0]) - Number(right[0]),
  );

  const updateHolidayMultiplier = (day: number, value: number) => {
    setHolidayMultipliers({
      ...holidayMultipliers,
      [day]: value,
    });
  };

  const addHolidayRow = () => {
    let candidate = 1;
    while (holidayMultipliers[candidate] !== undefined && candidate <= 31) {
      candidate += 1;
    }
    if (candidate <= 31) {
      setHolidayMultipliers({
        ...holidayMultipliers,
        [candidate]: 1.5,
      });
    }
  };

  const removeHolidayRow = (day: number) => {
    const next = { ...holidayMultipliers };
    delete next[day];
    setHolidayMultipliers(next);
  };

  const updateAdvance = (employee: string, raw: string) => {
    const numeric = Number(raw.replace(/\D/g, ""));
    setEmployeeAdvances({
      ...employeeAdvances,
      [employee]: Number.isFinite(numeric) ? numeric : 0,
    });
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">Review Employees</h1>
      <p className="text-sm text-gray-600">
        Step 2 of 3 — Enter hourly wage per employee and review attendance
        issues.
      </p>

      <EmployeeWageTable
        employees={employees}
        hourlyRates={employeeHourlyRates}
        onChange={handleRateChange}
        errors={errors}
      />

      <AttendanceIssuesTable issues={issues} />

      <div className="space-y-2 rounded-md border p-4">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold text-gray-800">Holiday Multipliers</h2>
          <button
            type="button"
            onClick={addHolidayRow}
            className="rounded-md border border-gray-300 px-3 py-1 text-sm text-gray-700 hover:bg-gray-50"
          >
            Add day
          </button>
        </div>
        <p className="text-sm text-gray-600">
          Optional. Multiplier affects hourly pay only.
        </p>
        <div className="space-y-2">
          {holidayEntries.map(([dayRaw, multiplier]) => {
            const day = Number(dayRaw);
            return (
              <div key={day} className="flex items-center gap-2">
                <input
                  type="number"
                  min={1}
                  max={31}
                  value={day}
                  onChange={(e) => {
                    const newDay = Number(e.target.value);
                    if (!Number.isInteger(newDay) || newDay < 1 || newDay > 31) {
                      return;
                    }
                    const next = { ...holidayMultipliers };
                    const current = next[day];
                    delete next[day];
                    next[newDay] = current;
                    setHolidayMultipliers(next);
                  }}
                  className="w-24 rounded-md border border-gray-300 px-2 py-1 text-sm"
                />
                <input
                  type="number"
                  step={0.1}
                  min={0.1}
                  value={multiplier}
                  onChange={(e) => updateHolidayMultiplier(day, Number(e.target.value))}
                  className="w-24 rounded-md border border-gray-300 px-2 py-1 text-sm"
                />
                <button
                  type="button"
                  onClick={() => removeHolidayRow(day)}
                  className="rounded-md border border-gray-300 px-2 py-1 text-sm text-gray-700 hover:bg-gray-50"
                >
                  Remove
                </button>
              </div>
            );
          })}
          {holidayEntries.length === 0 && (
            <p className="text-sm text-gray-500">No holiday multipliers configured.</p>
          )}
        </div>
      </div>

      <div className="space-y-2 rounded-md border p-4">
        <h2 className="text-lg font-semibold text-gray-800">Salary Advances</h2>
        <p className="text-sm text-gray-600">Optional. Enter already-paid amounts.</p>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200 text-sm">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-3 py-2 text-left font-medium text-gray-700">Employee</th>
                <th className="px-3 py-2 text-left font-medium text-gray-700">Advance (VND)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100 bg-white">
              {employees.map((employee) => (
                <tr key={employee}>
                  <td className="px-3 py-2 text-gray-800">{employee}</td>
                  <td className="px-3 py-2">
                    <input
                      type="text"
                      inputMode="numeric"
                      value={employeeAdvances[employee] ?? 0}
                      onChange={(e) => updateAdvance(employee, e.target.value)}
                      className="w-40 rounded-md border border-gray-300 px-2 py-1 text-sm"
                    />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {error && <p className="text-sm text-danger">{error}</p>}

      <div className="mt-4 flex items-center justify-between">
        <button
          type="button"
          onClick={() => router.push("/")}
          className="rounded-md border border-gray-300 px-4 py-2 text-sm font-semibold text-gray-700 hover:bg-gray-50"
        >
          Back
        </button>
        <div className="flex items-center gap-4">
          {isGenerating && (
            <LoadingSpinner label="Generating payroll report..." />
          )}
          <button
            type="button"
            onClick={handleGeneratePayroll}
            disabled={!isFormValid || isGenerating}
            className="rounded-md bg-success px-5 py-2 text-sm font-semibold text-white shadow-sm hover:bg-green-700 disabled:cursor-not-allowed disabled:bg-gray-300"
          >
            Generate Payroll
          </button>
        </div>
      </div>
    </div>
  );
}

