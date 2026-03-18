const BASE_URL = "http://localhost:8000";

export type UploadAttendanceResponse = {
  file_id: string;
  filename: string;
  employees_detected: string[];
  hourly_rates?: Record<string, number>;
  issues?: Array<{
    employee: string;
    date: string;
    issue: string;
    note?: string;
  }>;
};

export type GeneratePayrollResponse = {
  filename: string;
  download_url: string;
};

export type PayrollHistoryEntry = {
  date: string;
  file_name: string;
  employees: number;
  download_url?: string;
  payroll_path?: string;
};

export async function uploadAttendance(
  file: File,
): Promise<UploadAttendanceResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(`${BASE_URL}/api/upload-attendance`, {
    method: "POST",
    body: formData,
  });

  if (!res.ok) {
    const message = await extractErrorMessage(res, "Upload failed");
    throw new Error(message);
  }

  return res.json();
}

export async function generatePayroll(params: {
  attendance_file_id: string;
  hourly_rates: Record<string, number>;
  holiday_multipliers?: Record<number, number>;
  advances?: Record<string, number>;
}): Promise<GeneratePayrollResponse> {
  if (!params.attendance_file_id || params.attendance_file_id === "string") {
    throw new Error("Missing attendance file ID. Please upload attendance again.");
  }

  const res = await fetch(`${BASE_URL}/api/generate-payroll`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(params),
  });

  if (!res.ok) {
    const message = await extractErrorMessage(
      res,
      "Failed to generate payroll",
    );
    throw new Error(message);
  }

  return res.json();
}

async function extractErrorMessage(
  response: Response,
  fallback: string,
): Promise<string> {
  try {
    const body = await response.json();
    if (typeof body?.detail === "string") {
      return body.detail;
    }
    if (body?.detail?.message) {
      return body.detail.message;
    }
    if (typeof body?.message === "string") {
      return body.message;
    }
  } catch {
    // Ignore JSON parse errors and use fallback message.
  }
  return fallback;
}

export async function getPayrollHistory(): Promise<PayrollHistoryEntry[]> {
  const res = await fetch(`${BASE_URL}/api/payroll-history`, {
    method: "GET",
    headers: {
      "Accept": "application/json",
    },
    cache: "no-store",
  });

  if (!res.ok) {
    throw new Error("Failed to load payroll history");
  }

  return res.json();
}

