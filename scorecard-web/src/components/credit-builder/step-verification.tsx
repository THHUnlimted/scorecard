"use client";

import type { StepResponse } from "@/lib/api-client";
import { getVerificationLabel } from "@/lib/path-helpers";

interface StepVerificationProps {
  step: StepResponse;
}

export function StepVerification({ step }: StepVerificationProps) {
  if (!step.verification_type) return null;

  const label = getVerificationLabel(step.verification_type);
  const isAuto =
    step.verification_type === "score_check" ||
    step.verification_type === "account_update";

  return (
    <div className="rounded-xl border border-gray-100 bg-gray-50 p-4">
      <h3 className="text-xs font-semibold uppercase tracking-wide text-gray-500">
        Verification
      </h3>
      <div className="mt-2 flex items-center gap-2">
        <span className="rounded-full bg-white px-2.5 py-0.5 text-xs font-medium text-navy shadow-sm">
          {label}
        </span>
        {isAuto && (
          <span className="text-xs text-gray-400">
            Auto-verification runs every 6 hours
          </span>
        )}
      </div>
      {step.verification_notes && (
        <p className="mt-2 text-xs text-gray-500">{step.verification_notes}</p>
      )}
    </div>
  );
}
