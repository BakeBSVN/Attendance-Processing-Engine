"use client";

import Link from "next/link";
import React from "react";

export function Navbar() {
  return (
    <nav className="w-full border-b bg-white">
      <div className="mx-auto flex max-w-4xl items-center justify-between px-4 py-3">
        <Link href="/" className="text-lg font-semibold text-primary">
          Attendance Payroll Generator
        </Link>
        <div className="flex gap-4 text-sm">
          <Link href="/" className="text-gray-600 hover:text-primary">
            Upload
          </Link>
          <Link href="/history" className="text-gray-600 hover:text-primary">
            History
          </Link>
        </div>
      </div>
    </nav>
  );
}

