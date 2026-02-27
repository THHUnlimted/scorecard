"use client";

import type { StepResponse, ContingencyOption } from "@/lib/api-client";
import { useStartStep, useCompleteStep, useFailStep } from "@/hooks/use-paths";
import { formatDate } from "@/lib/format";

interface StepActionsProps {
  step: StepResponse;
  pathId: string;
  onFailed: (contingencies: ContingencyOption[]) => void;
}

export function StepActions({ step, pathId, onFailed }: StepActionsProps) {
  const startMutation = useStartStep(pathId);
  const completeMutation = useCompleteStep(pathId);
  const failMutation = useFailStep(pathId);

  switch (step.status) {
    case "available":
      return (
        <button
          onClick={() => startMutation.mutate(step.id)}
          disabled={startMutation.isPending}
          className="rounded-full bg-electric-blue px-5 py-2 text-sm font-medium text-white transition-colors hover:bg-electric-blue-light disabled:opacity-50"
          aria-label="Start this step"
        >
          {startMutation.isPending ? "Starting..." : "Start"}
        </button>
      );

    case "in_progress":
      return (
        <div className="flex flex-wrap gap-3">
          <button
            onClick={() =>
              completeMutation.mutate({ stepId: step.id })
            }
            disabled={completeMutation.isPending}
            className="rounded-full bg-green-600 px-5 py-2 text-sm font-medium text-white transition-colors hover:bg-green-700 disabled:opacity-50"
            aria-label="Mark step as complete"
          >
            {completeMutation.isPending ? "Completing..." : "Mark Complete"}
          </button>
          <button
            onClick={() => {
              failMutation.mutate(
                { stepId: step.id },
                { onSuccess: (data) => onFailed(data.contingencies ?? []) }
              );
            }}
            disabled={failMutation.isPending}
            className="rounded-full border border-red-300 px-5 py-2 text-sm font-medium text-red-600 transition-colors hover:bg-red-50 disabled:opacity-50"
            aria-label="Report an issue with this step"
          >
            {failMutation.isPending ? "Reporting..." : "Report Issue"}
          </button>
        </div>
      );

    case "completed":
      return (
        <div className="flex items-center gap-2">
          <svg
            className="h-5 w-5 text-green-500"
            fill="none"
            viewBox="0 0 24 24"
            strokeWidth={2}
            stroke="currentColor"
            aria-hidden="true"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M9 12.75L11.25 15 15 9.75M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
            />
          </svg>
          <span className="text-sm font-medium text-green-700">
            Completed{step.completed_at ? ` on ${formatDate(step.completed_at)}` : ""}
          </span>
        </div>
      );

    case "failed":
      return (
        <div className="flex items-center gap-2">
          <svg
            className="h-5 w-5 text-red-500"
            fill="none"
            viewBox="0 0 24 24"
            strokeWidth={2}
            stroke="currentColor"
            aria-hidden="true"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M12 9v3.75m9-.75a9 9 0 11-18 0 9 9 0 0118 0zm-9 3.75h.008v.008H12v-.008z"
            />
          </svg>
          <span className="text-sm font-medium text-red-700">
            Failed — see contingency options below
          </span>
        </div>
      );

    case "locked":
      return (
        <div className="flex items-center gap-2 text-gray-400">
          <svg
            className="h-5 w-5"
            fill="none"
            viewBox="0 0 24 24"
            strokeWidth={1.5}
            stroke="currentColor"
            aria-hidden="true"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M16.5 10.5V6.75a4.5 4.5 0 10-9 0v3.75m-.75 11.25h10.5a2.25 2.25 0 002.25-2.25v-6.75a2.25 2.25 0 00-2.25-2.25H6.75a2.25 2.25 0 00-2.25 2.25v6.75a2.25 2.25 0 002.25 2.25z"
            />
          </svg>
          <span className="text-sm">Locked — complete dependencies first</span>
        </div>
      );

    default:
      return (
        <span className="text-sm text-gray-500">
          {step.status === "skipped" ? "Skipped" : step.status}
        </span>
      );
  }
}
