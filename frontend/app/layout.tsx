import type { Metadata } from "next";
import "./globals.css";

import { PayrollProvider } from "../context/PayrollContext";
import { Layout } from "../components/Layout";

export const metadata: Metadata = {
  title: "Attendance Payroll Generator",
  description: "Simple payroll generation from attendance Excel files",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="bg-gray-100 min-h-screen">
        <PayrollProvider>
          <Layout>{children}</Layout>
        </PayrollProvider>
      </body>
    </html>
  );
}

