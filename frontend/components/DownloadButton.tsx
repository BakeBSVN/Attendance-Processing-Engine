"use client";

import React from "react";

type Props = {
  downloadUrl: string | null;
};

export function DownloadButton({ downloadUrl }: Props) {
  if (!downloadUrl) {
    return (
      <button
        type="button"
        disabled
        className="rounded-md bg-gray-300 px-4 py-2 text-sm font-semibold text-gray-600"
      >
        Download Excel
      </button>
    );
  }

  return (
    <a
      href={downloadUrl}
      className="inline-flex items-center justify-center rounded-md bg-primary px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-blue-700"
      download
    >
      Download Excel
    </a>
  );
}

