"use client";

import type { FactorAssessmentResponse } from "@/lib/api-client";

interface ConditionTheme {
  bg: string;
  text: string;
  badge: string;
  gainBg: string;
  gainText: string;
}

interface DiagnosticFactorCardProps {
  factor: FactorAssessmentResponse;
  isSelected: boolean;
  onSelect: () => void;
}

// ─── Condition-based color tiers (red = worst, green = best) ───
const CONDITION_RED: ConditionTheme = {
  bg: "bg-red-500",
  text: "text-white",
  badge: "bg-red-100 text-red-800",
  gainBg: "bg-red-50",
  gainText: "text-red-700",
};
const CONDITION_YELLOW: ConditionTheme = {
  bg: "bg-amber-400",
  text: "text-gray-900",
  badge: "bg-amber-100 text-amber-800",
  gainBg: "bg-amber-50",
  gainText: "text-amber-700",
};
const CONDITION_GREEN: ConditionTheme = {
  bg: "bg-emerald-500",
  text: "text-white",
  badge: "bg-emerald-100 text-emerald-800",
  gainBg: "bg-emerald-50",
  gainText: "text-emerald-700",
};

/** Determine color tier from the max potential point gain */
function getConditionTheme(maxGain: number): ConditionTheme {
  if (maxGain >= 25) return CONDITION_RED;
  if (maxGain >= 10) return CONDITION_YELLOW;
  return CONDITION_GREEN;
}

// ─── Per-factor icon abbreviations (identity, not color) ───
const FACTOR_ICONS: Record<string, string> = {
  payment_history: "PH",
  "Payment History": "PH",
  credit_utilization: "CU",
  "Credit Utilization": "CU",
  credit_age: "CA",
  "Credit Age": "CA",
  credit_mix: "CM",
  "Credit Mix": "CM",
  inquiries: "IQ",
  Inquiries: "IQ",
  new_credit: "IQ",
  "New Credit": "IQ",
};

const FACTOR_LABELS: Record<string, string> = {
  payment_history: "Payment History",
  "Payment History": "Payment History",
  credit_utilization: "Credit Utilization",
  "Credit Utilization": "Credit Utilization",
  credit_age: "Credit Age",
  "Credit Age": "Credit Age",
  credit_mix: "Credit Mix",
  "Credit Mix": "Credit Mix",
  inquiries: "Inquiries",
  Inquiries: "Inquiries",
  new_credit: "New Credit",
  "New Credit": "New Credit",
};

function formatStatus(status: string): string {
  return status
    .split("_")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

export function DiagnosticFactorCard({
  factor,
  isSelected,
  onSelect,
}: DiagnosticFactorCardProps) {
  const icon = FACTOR_ICONS[factor.factor_name] ?? "??";
  const label = FACTOR_LABELS[factor.factor_name] ?? factor.factor_name;
  const firstItem = factor.specific_items[0];
  const absLow = Math.abs(factor.contribution_estimate_low);
  const absHigh = Math.abs(factor.contribution_estimate_high);
  const low = Math.min(absLow, absHigh);
  const high = Math.max(absLow, absHigh);
  const maxGain = high;
  const isHealthy = maxGain === 0;
  const gainLabel = low === high ? `${high}` : `${low}\u2013${high}`;
  const theme = getConditionTheme(maxGain);

  return (
    <div className="overflow-hidden rounded-2xl shadow-xl">
      {/* Collapsed header */}
      <button
        onClick={onSelect}
        className={`flex w-full items-center gap-3 px-4 py-3.5 ${theme.bg} ${theme.text}`}
        aria-label={`${label} factor card`}
        aria-expanded={isSelected}
      >
        {/* Icon circle */}
        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-white/20 text-sm font-bold">
          {icon}
        </div>

        {/* Name */}
        <span className="flex-1 text-left text-base font-semibold">
          {label}
        </span>

        {/* Pill — "Looks Good" for healthy, point gain for others */}
        {isHealthy ? (
          <span className="flex items-center gap-1 rounded-full bg-white/20 px-2.5 py-1 text-sm font-bold">
            <svg
              className="h-3.5 w-3.5"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              strokeWidth={3}
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M4.5 12.75l6 6 9-13.5"
              />
            </svg>
            Looks Good
          </span>
        ) : (
          <span className="flex items-center gap-1 rounded-full bg-white/20 px-2.5 py-1 text-sm font-bold">
            <svg
              className="h-3.5 w-3.5"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              strokeWidth={3}
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M4.5 10.5L12 3m0 0l7.5 7.5M12 3v18"
              />
            </svg>
            {gainLabel}
          </span>
        )}

        {/* Chevron */}
        <svg
          className={`h-5 w-5 shrink-0 transition-transform duration-200 ${
            isSelected ? "rotate-90" : ""
          }`}
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          strokeWidth={2}
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            d="M9 5l7 7-7 7"
          />
        </svg>
      </button>

      {/* Expanded details */}
      {isSelected && (
        <div className="space-y-3 bg-white p-4">
          {/* Status + weight */}
          <div className="flex items-center gap-2">
            <span
              className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${theme.badge}`}
              data-testid="status-badge"
            >
              {formatStatus(factor.status)}
            </span>
            <span className="text-xs text-gray-500">
              {Math.round(factor.weight * 100)}% of score
            </span>
          </div>

          {/* Gain banner (positive for healthy, improvement for others) */}
          {isHealthy ? (
            <div className="flex items-center gap-3 rounded-xl bg-emerald-50 px-4 py-3">
              <svg
                className="h-6 w-6 text-emerald-600"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
                strokeWidth={2.5}
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  d="M9 12.75L11.25 15 15 9.75M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                />
              </svg>
              <span className="text-sm font-semibold text-emerald-700">
                This factor is in great shape — keep it up!
              </span>
            </div>
          ) : (
            <div
              className={`flex items-center gap-3 rounded-xl ${theme.gainBg} px-4 py-3`}
            >
              <svg
                className={`h-6 w-6 ${theme.gainText}`}
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
                strokeWidth={2.5}
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  d="M4.5 10.5L12 3m0 0l7.5 7.5M12 3v18"
                />
              </svg>
              <span
                className={`font-display text-2xl font-black ${theme.gainText}`}
              >
                {gainLabel}
              </span>
              <span
                className={`text-sm font-medium ${theme.gainText} opacity-70`}
              >
                point gain
              </span>
            </div>
          )}

          {/* Creditor details */}
          {firstItem && (
            <div className="text-sm text-gray-600">
              <p className="font-medium text-gray-800">
                {firstItem.creditor_name}
              </p>
              <p className="mt-0.5">{firstItem.description}</p>
            </div>
          )}

          {/* Statistical framing */}
          {factor.statistical_framing && (
            <p className="text-xs italic text-gray-400">
              {factor.statistical_framing}
            </p>
          )}

          {/* CTA */}
          {isHealthy ? (
            <p className="text-sm font-semibold text-emerald-600">
              No action needed &#10003;
            </p>
          ) : (
            <p className="text-sm font-semibold text-electric-blue">
              Fix this &rarr;
            </p>
          )}
        </div>
      )}
    </div>
  );
}
