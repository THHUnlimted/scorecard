"use client";

import type { ContingencyOption } from "@/lib/api-client";
import { useApplyContingency } from "@/hooks/use-paths";

interface StepContingenciesProps {
  pathId: string;
  stepId: string;
  contingencies: ContingencyOption[];
}

export function StepContingencies({
  pathId,
  stepId,
  contingencies,
}: StepContingenciesProps) {
  const applyMutation = useApplyContingency(pathId);

  if (contingencies.length === 0) return null;

  return (
    <div className="rounded-xl border border-red-100 bg-red-50 p-4">
      <h3 className="text-xs font-semibold uppercase tracking-wide text-red-600">
        Contingency Options
      </h3>
      <div className="mt-3 space-y-3">
        {contingencies.map((option) => (
          <div
            key={option.id}
            className="rounded-lg bg-white p-3 shadow-sm"
          >
            <h4 className="text-sm font-medium text-navy">{option.title}</h4>
            {option.description && (
              <p className="mt-1 text-xs text-gray-500">
                {option.description}
              </p>
            )}
            <button
              onClick={() =>
                applyMutation.mutate({
                  stepId,
                  data: { contingency_id: option.id },
                })
              }
              disabled={applyMutation.isPending}
              className="mt-2 rounded-full border border-electric-blue px-4 py-1 text-xs font-medium text-electric-blue transition-colors hover:bg-electric-blue hover:text-white disabled:opacity-50"
              aria-label={`Apply contingency: ${option.title}`}
            >
              {applyMutation.isPending ? "Applying..." : "Apply"}
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
