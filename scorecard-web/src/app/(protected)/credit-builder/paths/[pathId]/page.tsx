"use client";

import { use } from "react";
import Link from "next/link";
import { usePathDetail, usePathSteps, usePathProgress } from "@/hooks/use-paths";
import { useRecalculations } from "@/hooks/use-recalculations";
import { getStrategyDisplay, getStepStatusDisplay } from "@/lib/path-helpers";
import { LoadingSpinner } from "@/components/ui/loading-spinner";
import { ErrorDisplay } from "@/components/ui/error-display";
import { ProgressBar } from "@/components/credit-builder/progress-bar";
import { RecalculationBanner } from "@/components/credit-builder/recalculation-banner";
import { StepCard } from "@/components/credit-builder/step-card";
import {
  TimelineContainer,
  TimelineItem,
} from "@/components/shared/timeline";

interface PageProps {
  params: Promise<{ pathId: string }>;
}

export default function PathDetailPage({ params }: PageProps) {
  const { pathId } = use(params);
  const pathQuery = usePathDetail(pathId);
  const stepsQuery = usePathSteps(pathId);
  const progressQuery = usePathProgress(pathId);
  const recalcQuery = useRecalculations();

  const isLoading =
    pathQuery.isPending || stepsQuery.isPending || progressQuery.isPending;
  const hasError =
    pathQuery.isError || stepsQuery.isError || progressQuery.isError;

  if (isLoading) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-8">
        <BackLink />
        <LoadingSpinner label="Loading path details..." />
      </div>
    );
  }

  if (hasError) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-8">
        <BackLink />
        <ErrorDisplay
          error={pathQuery.error || stepsQuery.error || progressQuery.error}
          onRetry={() => {
            pathQuery.refetch();
            stepsQuery.refetch();
            progressQuery.refetch();
          }}
        />
      </div>
    );
  }

  const path = pathQuery.data!;
  const steps = stepsQuery.data?.steps ?? [];
  const progress = progressQuery.data!;
  const strategy = getStrategyDisplay(path.strategy);
  const timelineMonths = Math.ceil(path.estimated_timeline_days / 30);

  // Find the first "available" step to highlight as next
  const nextAvailableId = steps.find((s) => s.status === "available")?.id;

  // Check for recalculations since path creation
  const recentRecalc = recalcQuery.data?.recalculations?.find(
    (r) =>
      r.old_path_id === pathId &&
      new Date(r.created_at) >= new Date(path.created_at)
  );

  return (
    <div className="mx-auto max-w-2xl px-4 py-8">
      <BackLink />

      {/* Path header */}
      <div className="mb-4">
        <div className="flex items-center gap-2">
          <span
            className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ${strategy.color}`}
          >
            {strategy.label}
          </span>
          <span className="text-xs text-gray-500">
            ~{timelineMonths} {timelineMonths === 1 ? "month" : "months"}
          </span>
        </div>
        <h1 className="mt-2 font-display text-2xl font-bold text-navy">
          {path.title}
        </h1>
        {path.description && (
          <p className="mt-1 text-sm text-gray-500">{path.description}</p>
        )}
      </div>

      {/* Progress bar */}
      <div className="mb-4">
        <ProgressBar
          total={progress.total_steps}
          completed={progress.completed}
          percentComplete={progress.percent_complete}
        />
      </div>

      {/* Recalculation banner */}
      {recentRecalc && (
        <div className="mb-4">
          <RecalculationBanner recalculation={recentRecalc} pathId={pathId} />
        </div>
      )}

      {/* Step timeline */}
      <div className="mt-6">
        <h2 className="mb-3 text-sm font-semibold text-navy">Steps</h2>
        <TimelineContainer aria-label="Path steps timeline">
          {steps.map((step, index) => {
            const display = getStepStatusDisplay(step.status);
            return (
              <TimelineItem
                key={step.id}
                dotVariant={display.dotVariant}
                dotColor={display.dotColor}
                pulsing={display.pulsing}
                showConnector={index < steps.length - 1}
              >
                <StepCard
                  step={step}
                  pathId={pathId}
                  isNextAvailable={step.id === nextAvailableId}
                />
              </TimelineItem>
            );
          })}
        </TimelineContainer>
      </div>
    </div>
  );
}

function BackLink() {
  return (
    <Link
      href="/credit-builder/paths"
      className="mb-4 inline-flex items-center gap-1 text-sm text-gray-500 hover:text-navy"
      aria-label="Back to path selection"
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
      All Paths
    </Link>
  );
}
