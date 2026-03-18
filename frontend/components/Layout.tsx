"use client";

import React, { ReactNode } from "react";

import { Navbar } from "./Navbar";

export function Layout({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <main className="mx-auto flex max-w-3xl flex-col items-center px-4 py-8">
        <div className="w-full rounded-lg bg-white p-6 shadow-md">
          {children}
        </div>
      </main>
    </div>
  );
}

