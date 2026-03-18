"use client";

import React from "react";

import { AttendanceIssue } from "../context/PayrollContext";

type Props = {
  issues: AttendanceIssue[];
};

function getRowClasses(issueCode: string): string {
  if (issueCode === "MISSING_CHECK_IN" || issueCode === "MISSING_CHECK_OUT") {
    return "bg-yellow-50";
  }
  if (issueCode === "AMBIGUOUS_SHIFT" || issueCode === "AMBIGUOUS") {
    return "bg-orange-50";
  }
  return "";
}

function getHumanReadableIssue(issueCode: string): string {
  switch (issueCode) {
    case "MISSING_CHECK_IN":
      return "Missing check-in";
    case "MISSING_CHECK_OUT":
      return "Missing check-out";
    case "AMBIGUOUS":
    case "AMBIGUOUS_SHIFT":
      return "Ambiguous shift";
    default:
      return issueCode;
  }
}

export function AttendanceIssuesTable({ issues }: Props) {
  return (
    <div className="mt-8 space-y-2">
      <h2 className="text-lg font-semibold text-gray-800">
        Attendance Issues (preview)
      </h2>
      <p className="text-sm text-gray-600">
        Please review potential problems before generating payroll.
      </p>
      <div className="overflow-x-auto rounded-md border">
        <table className="min-w-full divide-y divide-gray-200 text-sm">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-4 py-2 text-left font-medium text-gray-700">
                Employee
              </th>
              <th className="px-4 py-2 text-left font-medium text-gray-700">
                Date
              </th>
              <th className="px-4 py-2 text-left font-medium text-gray-700">
                Issue
              </th>
              <th className="px-4 py-2 text-left font-medium text-gray-700">
                Suggested Fix
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100 bg-white">
            {issues.map((issue) => (
              <tr
                key={`${issue.employee}-${issue.date}-${issue.issue}`}
                className={getRowClasses(issue.issue)}
              >
                <td className="px-4 py-2 text-gray-800">{issue.employee}</td>
                <td className="px-4 py-2 text-gray-800">{issue.date}</td>
                <td className="px-4 py-2 text-gray-800">
                  {getHumanReadableIssue(issue.issue)}
                </td>
                <td className="px-4 py-2 text-gray-700">
                  {issue.note ?? ""}
                </td>
              </tr>
            ))}
            {issues.length === 0 && (
              <tr>
                <td
                  colSpan={4}
                  className="px-4 py-4 text-center text-sm text-gray-500"
                >
                  No issues detected.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

