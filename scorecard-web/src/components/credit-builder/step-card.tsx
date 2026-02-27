"use client";

import Link from "next/link";
import type { StepResponse } from "@/lib/api-client";
import { getStepStatusDisplay, getActionTypeLabel } from "@/lib/path-helpers";

interface StepCardProps {
  step: StepResponse;
  pathId: string;
  isNextAvailable: boolean;
}

export function StepCard({ step, pathId, isNextAvailable }: StepCardProps) {
  const status = getStepStatusDisplay(step.status);

  return (
    <Link
      href={`/credit-builder/paths/${pathId}/steps/${step.id}`}
      className={`block rounded-xl bg-white p-4 shadow-sm transition-shadow hover:shadow-md ${
        isNextAvailable ? "ring-2 ring-electric-blue ring-offset-2" : ""
      } ${status.muted ? "opacity-60" : ""}`}
      aria-label={`Step: ${step.title} — ${status.label}`}
    >
      <div className="flex items-center justify-between gap-2">
        <h4 className="text-sm font-semibold text-navy truncate">
          {step.title}
        </h4>
        <span
          className={`shrink-0 rounded-full px-2 py-0.5 text-xs font-medium ${
            step.status === "completed"
              ? "bg-green-100 text-green-700"
              : step.status === "in_progress"
                ? "bg-blue-100 text-electric-blue"
                : step.status === "failed"
                  ? "bg-red-100 text-red-700"
                  : step.status === "available"
                    ? "bg-blue-50 text-electric-blue"
                    : "bg-gray-100 text-gray-500"
          }`}
        >
          {status.label}
        </span>
      </div>
      <div className="mt-1.5 flex flex-wrap gap-x-3 gap-y-1 text-xs text-gray-500">
        <span>{getActionTypeLabel(step.action_type)}</span>
        <span>
          {step.estimated_duration_days === 1
            ? "1 day"
            : `${step.estimated_duration_days} days`}
        </span>
        <span>
          +{step.estimated_score_impact_low} to +{step.estimated_score_impact_high} pts
        </span>
      </div>
    </Link>
  );
}
