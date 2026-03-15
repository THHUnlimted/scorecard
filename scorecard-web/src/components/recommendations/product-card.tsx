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
      return <span className="text-green-500">&#10003;</span>;
    case "fail":
      return <span className="text-red-500">&#10007;</span>;
    default:
      return <span className="text-amber-500">&#9888;</span>;
  }
}

function outcomeBadge(outcome: string) {
  switch (outcome) {
    case "approved":
      return "bg-green-100 text-green-800";
    case "denied":
      return "bg-red-100 text-red-800";
    default:
      return "bg-amber-100 text-amber-800";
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
    <article className="overflow-hidden rounded-card bg-white shadow-lg">
      {/* Hero gradient */}
      <div className="bg-gradient-to-br from-deep-navy to-electric-blue px-5 py-4">
        <div className="flex items-start justify-between">
          <div>
            <p className="text-xs font-medium text-white/70">{product.issuer}</p>
            <h3 className="font-display text-lg font-bold text-white">
              {product.product_name}
            </h3>
          </div>
          <div className="flex flex-col items-end gap-1">
            <ApprovalBadge level={badgeLevel} />
            <span className="text-xs font-semibold text-white/90">
              {likelihood}% Match
            </span>
            {existingOutcome && (
              <span
                className={`rounded-full px-2 py-0.5 text-xs font-medium capitalize ${outcomeBadge(existingOutcome.outcome)}`}
              >
                {existingOutcome.outcome}
              </span>
            )}
          </div>
        </div>
      </div>

      {/* Highlights */}
      <div className="border-b border-gray-100 px-5 py-3">
        <div className="flex flex-wrap gap-3 text-xs text-gray-600">
          <span>Annual Fee: {formatFee(product.annual_fee)}</span>
          {product.signup_bonus_description && (
            <span className="font-medium text-electric-blue">
              {product.signup_bonus_description}
            </span>
          )}
          <span className="capitalize">
            {formatEnumLabel(product.category)}
          </span>
        </div>
      </div>

      {/* Criteria checklist */}
      <div className="px-5 py-3 space-y-1.5">
        {criteria_breakdown
          .filter((c) => c.status !== "not_applicable")
          .map((c) => (
            <div
              key={c.criterion}
              className="flex items-center justify-between text-xs"
            >
              <div className="flex items-center gap-1.5">
                {criterionIcon(c.status)}
                <span className="capitalize text-gray-700">
                  {formatEnumLabel(c.criterion)}
                </span>
              </div>
              <span className="text-gray-500">
                {c.user_value != null ? Math.round(c.user_value) : "?"} /{" "}
                {c.product_threshold != null
                  ? Math.round(c.product_threshold)
                  : "N/A"}
              </span>
            </div>
          ))}

        {special_requirements.map((req) => (
          <div
            key={req.requirement_key}
            className="flex items-center gap-1.5 text-xs"
          >
            {criterionIcon(req.status)}
            <span className="text-gray-700">{req.description}</span>
          </div>
        ))}
      </div>

      {/* CTAs */}
      <div className="flex gap-2 border-t border-gray-100 px-5 py-3">
        <button
          onClick={() => onApply(product.id)}
          disabled={isApplying}
          className="flex-1 rounded-lg bg-electric-blue px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-electric-blue-light disabled:opacity-50"
        >
          {isApplying ? "Opening..." : "Apply"}
        </button>
        <Link
          href={`/cards/score-builder/${product.id}`}
          className="flex-1 rounded-lg border border-gray-200 px-4 py-2 text-center text-sm font-medium text-gray-700 transition-colors hover:bg-gray-50"
        >
          Details
        </Link>
      </div>
    </article>
  );
}
