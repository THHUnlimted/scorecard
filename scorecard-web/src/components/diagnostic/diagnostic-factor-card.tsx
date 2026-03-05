"use client";

import type { FactorAssessmentResponse } from "@/lib/api-client";

interface DiagnosticFactorCardProps {
  factor: FactorAssessmentResponse;
  isSelected: boolean;
  onSelect: () => void;
}

const STATUS_BADGE: Record<string, string> = {
  good: "bg-[#d4edda] text-[#155724]",
  needs_attention: "bg-[#fff3cd] text-[#856404]",
  critical: "bg-[#f8d7da] text-[#721c24]",
};

const STATUS_DOTS: Record<string, number> = {
  good: 5,
  needs_attention: 3,
  critical: 1,
};

const FACTOR_LABELS: Record<string, string> = {
  payment_history: "Payment History",
  credit_utilization: "Credit Utilization",
  credit_age: "Credit Age",
  credit_mix: "Credit Mix",
  inquiries: "Inquiries",
};

function formatWeight(weight: number): string {
  return `${Math.round(weight * 100)}%`;
}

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
  const filled = STATUS_DOTS[factor.status] ?? 1;
  const badgeClass = STATUS_BADGE[factor.status] ?? STATUS_BADGE.good;
  const label = FACTOR_LABELS[factor.factor_name] ?? factor.factor_name;
  const firstItem = factor.specific_items[0];

  return (
    <button
      onClick={onSelect}
      className={`w-64 shrink-0 snap-center rounded-card bg-white p-4 shadow-lg text-left transition-all ${
        isSelected ? "border-2 border-electric-blue" : "border-2 border-transparent"
      }`}
      aria-label={`${label} factor card`}
    >
      {/* Header: badge + name */}
      <div className="flex items-center justify-between">
        <span
          className={`rounded-full px-2 py-0.5 text-xs font-semibold ${badgeClass}`}
          data-testid="status-badge"
        >
          {formatStatus(factor.status)}
        </span>
      </div>

      <p className="mt-2 text-sm font-semibold text-navy">
        {label} · {formatWeight(factor.weight)}
      </p>

      {/* Impact range */}
      <p className="mt-1 font-display font-black text-2xl text-navy">
        +{factor.contribution_estimate_low} to +{factor.contribution_estimate_high} pts
      </p>

      {/* 5-dot indicator */}
      <div className="mt-2 flex gap-1" aria-label={`${filled} of 5 dots filled`}>
        {Array.from({ length: 5 }, (_, i) => (
          <span
            key={i}
            className={`h-2 w-2 rounded-full ${
              i < filled ? "bg-electric-blue" : "bg-gray-200"
            }`}
          />
        ))}
      </div>

      {/* First specific item */}
      {firstItem && (
        <div className="mt-3 text-xs text-gray-600">
          <p className="font-medium text-gray-800 truncate">{firstItem.creditor_name}</p>
          <p className="mt-0.5 line-clamp-2">{firstItem.description}</p>
        </div>
      )}

      {/* CTA */}
      <p className="mt-3 text-xs font-semibold text-electric-blue">
        Fix this →
      </p>

      {/* Statistical framing */}
      {factor.statistical_framing && (
        <p className="mt-2 text-xs text-gray-400 italic">
          {factor.statistical_framing}
        </p>
      )}
    </button>
  );
}
