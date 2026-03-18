"use client";

import React, { createContext, useContext, useState, ReactNode } from "react";

export type AttendanceIssue = {
  employee: string;
  date: string;
  issue: "MISSING_CHECK_IN" | "MISSING_CHECK_OUT" | "AMBIGUOUS_SHIFT" | string;
  note?: string;
};

export type PayrollResult = {
  filename: string;
  download_url: string;
  created_at?: string;
};

type PayrollContextValue = {
  attendanceFileId: string | null;
  setAttendanceFileId: (id: string | null) => void;
  employees: string[];
  setEmployees: (employees: string[]) => void;
  employeeHourlyRates: Record<string, number>;
  setEmployeeHourlyRates: (rates: Record<string, number>) => void;
  holidayMultipliers: Record<number, number>;
  setHolidayMultipliers: (values: Record<number, number>) => void;
  employeeAdvances: Record<string, number>;
  setEmployeeAdvances: (values: Record<string, number>) => void;
  issues: AttendanceIssue[];
  setIssues: (issues: AttendanceIssue[]) => void;
  payrollResult: PayrollResult | null;
  setPayrollResult: (result: PayrollResult | null) => void;
};

const PayrollContext = createContext<PayrollContextValue | undefined>(undefined);

export function PayrollProvider({ children }: { children: ReactNode }) {
  const [attendanceFileId, setAttendanceFileId] = useState<string | null>(null);
  const [employees, setEmployees] = useState<string[]>([]);
  const [employeeHourlyRates, setEmployeeHourlyRates] = useState<
    Record<string, number>
  >({});
  const [holidayMultipliers, setHolidayMultipliers] = useState<
    Record<number, number>
  >({});
  const [employeeAdvances, setEmployeeAdvances] = useState<
    Record<string, number>
  >({});
  const [issues, setIssues] = useState<AttendanceIssue[]>([]);
  const [payrollResult, setPayrollResult] = useState<PayrollResult | null>(null);

  const value: PayrollContextValue = {
    attendanceFileId,
    setAttendanceFileId,
    employees,
    setEmployees,
    employeeHourlyRates,
    setEmployeeHourlyRates,
    holidayMultipliers,
    setHolidayMultipliers,
    employeeAdvances,
    setEmployeeAdvances,
    issues,
    setIssues,
    payrollResult,
    setPayrollResult,
  };

  return (
    <PayrollContext.Provider value={value}>{children}</PayrollContext.Provider>
  );
}

export function usePayroll() {
  const ctx = useContext(PayrollContext);
  if (!ctx) {
    throw new Error("usePayroll must be used within a PayrollProvider");
  }
  return ctx;
}

