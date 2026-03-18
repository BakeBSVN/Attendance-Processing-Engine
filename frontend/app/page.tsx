"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";

import { FileUploader } from "../components/FileUploader";
import { LoadingSpinner } from "../components/LoadingSpinner";
import { usePayroll } from "../context/PayrollContext";
import { uploadAttendance } from "../lib/api";

export default function UploadPage() {
  const router = useRouter();
  const {
    setAttendanceFileId,
    setEmployees,
    setIssues,
    setEmployeeHourlyRates,
    setHolidayMultipliers,
    setEmployeeAdvances,
    setPayrollResult,
  } = usePayroll();
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleUpload = async () => {
    if (!selectedFile) {
      setError("Please select an Excel file first.");
      return;
    }

    setError(null);
    setIsUploading(true);
    setPayrollResult(null);

    try {
      const res = await uploadAttendance(selectedFile);
      setAttendanceFileId(res.file_id);
      setEmployees(res.employees_detected);
      setIssues(res.issues ?? []);
      setHolidayMultipliers({});
      setEmployeeAdvances({});
      // Initialize hourly rates to zero so validation can highlight missing ones.
      const initialRates: Record<string, number> = {};
      for (const emp of res.employees_detected) {
        initialRates[emp] = res.hourly_rates?.[emp] ?? 0;
      }
      setEmployeeHourlyRates(initialRates);
      router.push("/review");
    } catch (e) {
      setError(
        e instanceof Error
          ? e.message
          : "Upload failed. Please check the file and try again.",
      );
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">
        Attendance Payroll Generator
      </h1>
      <p className="text-sm text-gray-600">
        Step 1 of 3 — Upload your attendance Excel file. Supported formats:{" "}
        <code>.xls</code>, <code>.xlsx</code>.
      </p>

      <FileUploader
        onFileSelected={(file) => {
          setSelectedFile(file);
          setError(null);
        }}
      />

      {error && <p className="text-sm text-danger">{error}</p>}

      <div className="flex items-center justify-between">
        <button
          type="button"
          onClick={handleUpload}
          disabled={isUploading}
          className="inline-flex items-center justify-center rounded-md bg-primary px-5 py-2 text-sm font-semibold text-white shadow-sm hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-gray-300"
        >
          {isUploading ? "Processing attendance..." : "Upload and Continue"}
        </button>
        {isUploading && <LoadingSpinner label="Reconstructing shifts..." />}
      </div>
    </div>
  );
}

