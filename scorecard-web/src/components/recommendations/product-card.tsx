"use client";

import Link from "next/link";
import { ApprovalBadge } from "@/components/score-builder/approval-badge";
import { formatEnumLabel } from "@/lib/format";
import type { ProductRecommendation } from "@/lib/api-client";

interface ProductCardProps {
  recommendation: ProductRecommendation;
  onApply: (productId: string) => void;
  isApplying: boolean;
  existingOutcome?: { outcome: string; credit_line_amount?: number | null } | null;
}

function formatFee(cents: number): string {
  if (cents === 0) return "$0";
  return `$${(cents / 100).toFixed(0)}`;
}

function criterionIcon(status: string) {
  switch (status) {
    case "pass":
      return (
        <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-emerald-400/15 text-[11px] text-emerald-500">
          &#10003;
        </span>
      );
    case "fail":
      return (
        <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-red-400/15 text-[11px] text-red-500">
          &#10007;
        </span>
      );
    default:
      return (
        <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-amber-400/15 text-[11px] text-amber-500">
          &#9888;
        </span>
      );
  }
}

function outcomeBadge(outcome: string) {
  switch (outcome) {
    case "approved":
      return "bg-emerald-50 text-emerald-700 ring-1 ring-emerald-600/20";
    case "denied":
      return "bg-red-50 text-red-700 ring-1 ring-red-600/20";
    default:
      return "bg-amber-50 text-amber-700 ring-1 ring-amber-600/20";
  }
}

export function ProductCard({
  recommendation,
  onApply,
  isApplying,
  existingOutcome,
}: ProductCardProps) {
  const { product, likelihood, badge, criteria_breakdown, special_requirements } =
    recommendation;

  const badgeLevel = badge as
    | "Outstanding"
    | "Very Good"
    | "Good"
    | "Fair"
    | "Low Match";

  return (
    <article className="group overflow-hidden rounded-card bg-white shadow-lg ring-1 ring-black/[0.04] transition-all duration-300 hover:-translate-y-0.5 hover:shadow-xl">
      {/* Hero gradient with decorative shapes */}
      <div className="relative overflow-hidden bg-gradient-to-br from-navy via-navy/90 to-electric-blue px-5 py-5">
        {/* Decorative circles */}
        <div className="pointer-events-none absolute -right-6 -top-6 h-28 w-28 rounded-full bg-white/[0.04]" />
        <div className="pointer-events-none absolute right-10 -top-2 h-14 w-14 rounded-full bg-white/[0.03]" />
        <div className="pointer-events-none absolute -left-4 bottom--2 h-20 w-20 rounded-full bg-white/[0.02]" />

        <div className="relative flex items-start justify-between gap-3">
          <div className="min-w-0 space-y-0.5">
            <p className="text-[11px] font-medium uppercase tracking-wider text-white/50">
              {product.issuer}
            </p>
            <h3 className="font-display text-xl font-bold leading-tight text-white">
              {product.product_name}
            </h3>
            {existingOutcome && (
              <span
                className={`mt-1.5 inline-flex rounded-full px-2.5 py-0.5 text-[11px] font-semibold capitalize ${outcomeBadge(existingOutcome.outcome)}`}
              >
                {existingOutcome.outcome}
              </span>
            )}
          </div>

          <div className="flex shrink-0 flex-col items-end gap-2">
            <ApprovalBadge level={badgeLevel} />
            <div className="flex items-center gap-1.5 rounded-full bg-white/[0.1] px-3 py-1 backdrop-blur-sm">
              <div className="h-1.5 w-1.5 rounded-full bg-white/80" />
              <span className="text-[11px] font-bold tabular-nums text-white">
                {likelihood}% Match
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Quick stats chips */}
      <div className="flex flex-wrap items-center gap-1.5 border-b border-gray-100 px-5 py-3">
        <span className="rounded-md bg-gray-100/80 px-2.5 py-1 text-[11px] font-medium text-gray-600">
          Annual Fee: {formatFee(product.annual_fee)}
        </span>
        {product.signup_bonus_description && (
          <span className="rounded-md bg-electric-blue/[0.08] px-2.5 py-1 text-[11px] font-semibold text-electric-blue">
            {product.signup_bonus_description}
          </span>
        )}
        <span className="rounded-md bg-gray-100/80 px-2.5 py-1 text-[11px] font-medium capitalize text-gray-600">
          {formatEnumLabel(product.category)}
        </span>
      </div>

      {/* Criteria checklist */}
      <div className="space-y-2 px-5 py-3.5">
        {criteria_breakdown
          .filter((c) => c.status !== "not_applicable")
          .map((c) => (
            <div
              key={c.criterion}
              className="flex items-center justify-between"
            >
              <div className="flex items-center gap-2">
                {criterionIcon(c.status)}
                <span className="text-xs font-medium capitalize text-gray-700">
                  {formatEnumLabel(c.criterion)}
                </span>
              </div>
              {c.status !== "pass" && (
                <span className="rounded bg-gray-50 px-2 py-0.5 font-mono text-[11px] tabular-nums text-gray-500">
                  {c.user_value != null ? Math.round(c.user_value) : "?"} /{" "}
                  {c.product_threshold != null
                    ? Math.round(c.product_threshold)
                    : "N/A"}
                </span>
              )}
            </div>
          ))}

        {special_requirements.length > 0 && (
          <div className="space-y-2 border-t border-dashed border-gray-200/80 pt-2.5">
            {special_requirements.map((req) => (
              <div
                key={req.requirement_key}
                className="flex items-center gap-2"
              >
                {criterionIcon(req.status)}
                <span className="text-xs text-gray-600">{req.description}</span>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* CTAs */}
      <div className="flex gap-2.5 border-t border-gray-100 px-5 py-3.5">
        <button
          onClick={() => onApply(product.id)}
          disabled={isApplying}
          className="flex-1 rounded-xl bg-gradient-to-r from-electric-blue to-electric-blue-light px-4 py-2.5 text-sm font-semibold text-white shadow-md shadow-electric-blue/25 transition-all hover:shadow-lg hover:shadow-electric-blue/30 active:scale-[0.98] disabled:opacity-50 disabled:shadow-none"
        >
          {isApplying ? "Opening..." : "Apply"}
        </button>
        <Link
          href={`/cards/score-builder/${product.id}`}
          className="flex-1 rounded-xl border border-gray-200 bg-white px-4 py-2.5 text-center text-sm font-medium text-gray-700 transition-all hover:border-gray-300 hover:bg-gray-50 active:scale-[0.98]"
        >
          Details
        </Link>
      </div>
    </article>
  );
}
