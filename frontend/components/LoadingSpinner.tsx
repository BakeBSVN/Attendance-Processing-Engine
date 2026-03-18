"use client";

import React from "react";

export function LoadingSpinner({ label }: { label?: string }) {
  return (
    <div className="flex items-center gap-3 text-primary">
      <div className="h-5 w-5 animate-spin rounded-full border-2 border-primary border-t-transparent" />
      {label && <span className="text-sm font-medium">{label}</span>}
    </div>
  );
}

