"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import type { RecalculationResponse } from "@/lib/api-client";

interface RecalculationBannerProps {
  recalculation: RecalculationResponse;
  pathId: string;
}

export function RecalculationBanner({ recalculation, pathId }: RecalculationBannerProps) {
  // TODO(Phase 4): localStorage keys accumulate with no cleanup — add periodic
  // pruning or move dismissed state to server-side user preferences.
  const storageKey = `recalc-dismissed-${pathId}-${recalculation.id}`;
  const [dismissed, setDismissed] = useState(true);

  useEffect(() => {
    setDismissed(localStorage.getItem(storageKey) === "true");
  }, [storageKey]);

  if (dismissed) return null;

  function handleDismiss() {
    localStorage.setItem(storageKey, "true");
    setDismissed(true);
  }

  const summary =
    recalculation.diff_summary && typeof recalculation.diff_summary === "object"
      ? (recalculation.diff_summary as Record<string, unknown>).summary as string | undefined
      : null;

  return (
    <div
      className="rounded-card border border-amber-300 bg-amber-50 p-4 shadow-sm"
      role="alert"
      aria-label="Path recalculation notification"
    >
      <div className="flex items-start gap-3">
        <div className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-amber-200">
          <svg
            className="h-3 w-3 text-amber-700"
            fill="none"
            viewBox="0 0 24 24"
            strokeWidth={2}
            stroke="currentColor"
            aria-hidden="true"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M12 9v3.75m9-.75a9 9 0 11-18 0 9 9 0 0118 0zm-9 3.75h.008v.008H12v-.008z"
            />
          </svg>
        </div>
        <div className="flex-1 min-w-0">
          <h3 className="text-sm font-semibold text-amber-900">
            Your path was updated
          </h3>
          {summary && (
            <p className="mt-1 text-xs text-amber-700">{summary}</p>
          )}
          <div className="mt-2 flex items-center gap-3">
            <Link
              href={`/credit-builder/paths/${recalculation.new_path_id ?? pathId}`}
              className="text-xs font-medium text-amber-800 underline hover:text-amber-900"
            >
              View details
            </Link>
            <button
              onClick={handleDismiss}
              className="text-xs font-medium text-amber-600 hover:text-amber-800"
              aria-label="Dismiss recalculation notification"
            >
              Dismiss
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
