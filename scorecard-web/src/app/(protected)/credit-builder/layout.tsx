"use client";

import Link from "next/link";
import { NotificationBadge } from "@/components/notifications/notification-badge";

export default function CreditBuilderLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <div className="min-h-screen bg-scorecard-bg">
      {/* Minimal breadcrumb nav */}
      <nav
        className="border-b border-gray-200 bg-white px-4 py-3"
        aria-label="Credit Builder navigation"
      >
        <div className="mx-auto flex max-w-2xl items-center gap-4">
          <Link
            href="/credit-builder/diagnostic"
            className="text-sm font-medium text-gray-600 hover:text-navy"
          >
            Diagnostic
          </Link>
          <Link
            href="/credit-builder/paths"
            className="text-sm font-medium text-gray-600 hover:text-navy"
          >
            Paths
          </Link>
          <Link
            href="/credit-builder/simulate"
            className="text-sm font-medium text-gray-600 hover:text-navy"
          >
            Simulate
          </Link>
          <Link
            href="/scores/sources"
            className="text-sm font-medium text-gray-600 hover:text-navy"
          >
            Sources
          </Link>
          <div className="ml-auto">
            <NotificationBadge />
          </div>
        </div>
      </nav>
      {children}
    </div>
  );
}
