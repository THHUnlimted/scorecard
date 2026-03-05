"use client";

import type { ApprovalFactor } from "@/lib/score-builder-data.mock";
import { FactorGauge } from "./factor-gauge";
import { PercentileBar } from "./percentile-bar";

interface FactorCardProps {
  factor: ApprovalFactor;
  /** User's current value to position the gauge pin */
  userValue: number;
}

const statusBadgeStyles: Record<string, string> = {
  Strong: "bg-green-100 text-green-700",
  Good: "bg-blue-100 text-electric-blue",
  Fair: "bg-amber-100 text-amber-700",
  Weak: "bg-red-100 text-red-700",
};

export function FactorCard({ factor, userValue }: FactorCardProps) {
  return (
    <div className="w-64 shrink-0 snap-center rounded-card bg-white p-4 shadow-lg">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-navy">{factor.name}</h3>
        <span
          className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
            statusBadgeStyles[factor.status] ?? "bg-gray-100 text-gray-500"
          }`}
        >
          {factor.status}
        </span>
      </div>
      <div className="mt-3">
        <FactorGauge
          value={userValue}
          gaugeMin={factor.gaugeMin}
          gaugeMax={factor.gaugeMax}
          approvalZoneMin={factor.approvalZoneMin}
          approvalZoneMax={factor.approvalZoneMax}
        />
      </div>
      <div className="mt-3">
        <PercentileBar
          percentile={factor.percentile}
          text={factor.percentileText}
        />
      </div>
    </div>
  );
}
