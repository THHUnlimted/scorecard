"use client";

import { use, useState, useCallback } from "react";
import Link from "next/link";
import { usePathDetail, usePathSteps } from "@/hooks/use-paths";
import {
  getStepStatusDisplay,
  getActionTypeLabel,
} from "@/lib/path-helpers";
import { LoadingSpinner } from "@/components/ui/loading-spinner";
import { ErrorDisplay } from "@/components/ui/error-display";
import { StepActions } from "@/components/credit-builder/step-actions";
import { StepVerification } from "@/components/credit-builder/step-verification";
import { StepContingencies } from "@/components/credit-builder/step-contingencies";
import type { ContingencyOption } from "@/lib/api-client";
import { formatEnumLabel } from "@/lib/format";

interface PageProps {
  params: Promise<{ pathId: string; stepId: string }>;
}

export default function StepDetailPage({ params }: PageProps) {
  const { pathId, stepId } = use(params);
  const pathQuery = usePathDetail(pathId);
  const stepsQuery = usePathSteps(pathId);
  const [contingencies, setContingencies] = useState<ContingencyOption[]>([]);

  const handleFailed = useCallback((contingencies: ContingencyOption[]) => {
    setContingencies(contingencies);
  }, []);

  const isLoading = pathQuery.isPending || stepsQuery.isPending;
  const hasError = pathQuery.isError || stepsQuery.isError;

  if (isLoading) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-8">
        <BackLink pathId={pathId} />
        <LoadingSpinner label="Loading step details..." />
      </div>
    );
  }

  if (hasError) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-8">
        <BackLink pathId={pathId} />
        <ErrorDisplay
          error={pathQuery.error || stepsQuery.error}
          onRetry={() => {
            pathQuery.refetch();
            stepsQuery.refetch();
          }}
        />
      </div>
    );
  }

  const steps = stepsQuery.data?.steps ?? [];
  const step = steps.find((s) => s.id === stepId);

  if (!step) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-8">
        <BackLink pathId={pathId} />
        <ErrorDisplay
          error={new Error("Step not found")}
          onRetry={() => stepsQuery.refetch()}
        />
      </div>
    );
  }

  const status = getStepStatusDisplay(step.status);
  const dependencies = step.depends_on
    ? steps.filter((s) => step.depends_on!.includes(s.id))
    : [];

  return (
    <div className="mx-auto max-w-2xl px-4 py-8">
      <BackLink pathId={pathId} />

      {/* Step header */}
      <div className="mb-6">
        <div className="flex items-center gap-2">
          <span
            className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
              step.status === "completed"
                ? "bg-green-100 text-green-700"
                : step.status === "in_progress"
                  ? "bg-blue-100 text-electric-blue"
                  : step.status === "failed"
                    ? "bg-red-100 text-red-700"
                    : "bg-gray-100 text-gray-500"
            }`}
          >
            {status.label}
          </span>
          <span className="text-xs text-gray-500">
            {getActionTypeLabel(step.action_type)}
          </span>
        </div>
        <h1 className="mt-2 font-display text-2xl font-bold text-navy">
          {step.title}
        </h1>
      </div>

      {/* Instructions */}
      <section className="mb-6 rounded-xl border border-gray-100 bg-white p-4 shadow-sm">
        <h2 className="text-xs font-semibold uppercase tracking-wide text-gray-500">
          Instructions
        </h2>
        <p className="mt-2 text-sm text-gray-700">{step.description}</p>
        {step.action_params && Object.keys(step.action_params).length > 0 && (
          <dl className="mt-3 space-y-2">
            {Object.entries(step.action_params).map(([key, value]) => (
              <div key={key} className="flex gap-2 text-sm">
                <dt className="font-medium text-gray-500 capitalize">
                  {formatEnumLabel(key)}:
                </dt>
                <dd className="text-gray-700">{String(value)}</dd>
              </div>
            ))}
          </dl>
        )}
      </section>

      {/* Dependencies */}
      {dependencies.length > 0 && (
        <section className="mb-6 rounded-xl border border-gray-100 bg-white p-4 shadow-sm">
          <h2 className="text-xs font-semibold uppercase tracking-wide text-gray-500">
            Prerequisites
          </h2>
          <ul className="mt-2 space-y-2">
            {dependencies.map((dep) => {
              const depStatus = getStepStatusDisplay(dep.status);
              return (
                <li key={dep.id} className="flex items-center gap-2 text-sm">
                  <span
                    className={`inline-block h-2 w-2 rounded-full ${depStatus.dotColor}`}
                  />
                  <span className="text-gray-700">{dep.title}</span>
                  <span className="text-xs text-gray-400">
                    ({depStatus.label})
                  </span>
                </li>
              );
            })}
          </ul>
        </section>
      )}

      {/* Score impact */}
      <section className="mb-6 rounded-xl border border-gray-100 bg-white p-4 shadow-sm">
        <h2 className="text-xs font-semibold uppercase tracking-wide text-gray-500">
          Estimated Score Impact
        </h2>
        <p className="mt-2 text-lg font-semibold text-navy">
          +{step.estimated_score_impact_low} to +{step.estimated_score_impact_high}{" "}
          <span className="text-sm font-normal text-gray-500">points</span>
        </p>
        <p className="mt-1 text-xs text-gray-400">
          Est. duration: {step.estimated_duration_days}{" "}
          {step.estimated_duration_days === 1 ? "day" : "days"}
        </p>
      </section>

      {/* Verification */}
      <div className="mb-6">
        <StepVerification step={step} />
      </div>

      {/* Actions */}
      <div className="mb-6">
        <StepActions step={step} pathId={pathId} onFailed={handleFailed} />
      </div>

      {/* Contingencies (visible when step is failed) */}
      {step.status === "failed" && contingencies.length > 0 && (
        <div className="mb-6">
          <StepContingencies
            pathId={pathId}
            stepId={stepId}
            contingencies={contingencies}
          />
        </div>
      )}
    </div>
  );
}

function BackLink({ pathId }: { pathId: string }) {
  return (
    <Link
      href={`/credit-builder/paths/${pathId}`}
      className="mb-4 inline-flex items-center gap-1 text-sm text-gray-500 hover:text-navy"
      aria-label="Back to path detail"
    >
      <svg
        className="h-4 w-4"
        fill="none"
        viewBox="0 0 24 24"
        strokeWidth={1.5}
        stroke="currentColor"
        aria-hidden="true"
      >
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          d="M15.75 19.5L8.25 12l7.5-7.5"
        />
      </svg>
      Path Detail
    </Link>
  );
}
