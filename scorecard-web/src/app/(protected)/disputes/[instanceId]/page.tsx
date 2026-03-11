"use client";

import { use } from "react";
import Link from "next/link";
import {
  useDisputeState,
  useDisputeHistory,
  useLetterVersions,
  useGapList,
} from "@/hooks/use-disputes";
import { formatBureau } from "@/lib/dispute-states";
import { DisputeTimeline } from "@/components/disputes/dispute-timeline";
import { DisputeActions } from "@/components/disputes/dispute-actions";
import { LetterReview } from "@/components/disputes/letter-review";
import { GapRecommendations } from "@/components/disputes/gap-recommendations";
import { FcraDeadline } from "@/components/disputes/fcra-deadline";
import { HowToFileCard } from "@/components/disputes/how-to-file-card";
import { LoadingSpinner } from "@/components/ui/loading-spinner";
import { ErrorDisplay } from "@/components/ui/error-display";

interface PageProps {
  params: Promise<{ instanceId: string }>;
}

/**
 * Dispute detail page — renders the Credit Builder timeline UI,
 * letter review, actions, and gap recommendations using live API data.
 */
export default function DisputeDetailPage({ params }: PageProps) {
  const { instanceId } = use(params);
  const stateQuery = useDisputeState(instanceId);
  const historyQuery = useDisputeHistory(instanceId);
  const lettersQuery = useLetterVersions(instanceId);
  const gapsQuery = useGapList();

  const isLoading =
    stateQuery.isPending || historyQuery.isPending;

  const hasError = stateQuery.isError || historyQuery.isError;

  if (isLoading) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-8">
        <LoadingSpinner label="Loading dispute details..." />
      </div>
    );
  }

  if (hasError) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-8">
        <BackLink />
        <ErrorDisplay
          error={stateQuery.error || historyQuery.error}
          onRetry={() => {
            stateQuery.refetch();
            historyQuery.refetch();
          }}
        />
      </div>
    );
  }

  const state = stateQuery.data!;
  const history = historyQuery.data!;

  // Filter gap recommendations relevant to this dispute's source instance
  const relatedGaps =
    gapsQuery.data?.recommendations.filter(
      (g) => g.source_instance_id === instanceId
    ) ?? [];

  return (
    <div className="mx-auto max-w-2xl px-4 py-8">
      <BackLink />

      {/* Header */}
      <div className="mb-6">
        <div className="flex items-center gap-3">
          <h1 className="font-display text-2xl font-bold text-navy">
            Dispute Detail
          </h1>
          <span className="rounded-full bg-scorecard-bg px-3 py-1 text-xs font-medium text-gray-600">
            {formatBureau(state.bureau)}
          </span>
        </div>
        <p className="mt-1 text-sm text-gray-500">
          Instance: <span className="font-mono text-xs">{instanceId}</span>
        </p>
      </div>

      {/* FCRA deadline */}
      {state.response_due_at && (
        <div className="mb-4">
          <FcraDeadline responseDueAt={state.response_due_at} />
        </div>
      )}

      {/* State & Actions */}
      <div className="mb-4">
        <DisputeActions
          instanceId={instanceId}
          allowedTriggers={state.allowed_triggers}
        />
      </div>

      {/* Timeline */}
      <div className="mb-4">
        <DisputeTimeline
          transitions={history.transitions}
          currentState={state.current_state}
        />
      </div>

      {/* Letter review */}
      <div className="mb-4">
        {lettersQuery.isPending ? (
          <LoadingSpinner size="sm" label="Loading letters..." />
        ) : lettersQuery.isError ? (
          <ErrorDisplay
            error={lettersQuery.error}
            onRetry={() => lettersQuery.refetch()}
          />
        ) : (
          <LetterReview letters={lettersQuery.data?.letters ?? []} />
        )}
      </div>

      {/* How to file */}
      <div className="mb-4">
        <HowToFileCard bureau={state.bureau} />
      </div>

      {/* Gap recommendations */}
      {relatedGaps.length > 0 && (
        <div className="mb-4">
          <GapRecommendations recommendations={relatedGaps} />
        </div>
      )}
    </div>
  );
}

function BackLink() {
  return (
    <Link
      href="/disputes"
      className="mb-4 inline-flex items-center gap-1 text-sm text-gray-500 hover:text-electric-blue transition-colors"
    >
      <svg
        className="h-4 w-4"
        viewBox="0 0 20 20"
        fill="currentColor"
        aria-hidden="true"
      >
        <path
          fillRule="evenodd"
          d="M12.79 5.23a.75.75 0 01-.02 1.06L8.832 10l3.938 3.71a.75.75 0 11-1.04 1.08l-4.5-4.25a.75.75 0 010-1.08l4.5-4.25a.75.75 0 011.06.02z"
          clipRule="evenodd"
        />
      </svg>
      Back to Disputes
    </Link>
  );
}
