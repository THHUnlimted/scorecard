"use client";

interface SimulationDisclaimerProps {
  text: string;
}

/**
 * Prominent, non-collapsible disclaimer block.
 * CROA compliance requires: min 14px, high contrast, always visible.
 */
export function SimulationDisclaimer({ text }: SimulationDisclaimerProps) {
  return (
    <div
      className="rounded-xl border-2 border-amber-300 bg-amber-50 p-4"
      role="alert"
      aria-label="Important disclaimer"
    >
      <div className="flex items-start gap-2">
        <svg
          className="mt-0.5 h-5 w-5 shrink-0 text-amber-600"
          fill="none"
          viewBox="0 0 24 24"
          strokeWidth={2}
          stroke="currentColor"
          aria-hidden="true"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            d="M12 9v3.75m-9.303 3.376c-.866 1.5.217 3.374 1.948 3.374h14.71c1.73 0 2.813-1.874 1.948-3.374L13.949 3.378c-.866-1.5-3.032-1.5-3.898 0L2.697 16.126zM12 15.75h.007v.008H12v-.008z"
          />
        </svg>
        <p className="text-sm font-semibold leading-relaxed text-amber-900">
          {text}
        </p>
      </div>
    </div>
  );
}
