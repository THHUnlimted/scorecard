"use client";

import { useUser } from "@clerk/nextjs";
import type { GapRecommendation } from "@/lib/api-client";
import { usePrefillMutation, useDismissGapMutation } from "@/hooks/use-disputes";
import { formatBureau, formatGapType } from "@/lib/dispute-states";
import { ApiError } from "@/lib/api-client";

interface GapRecommendationsProps {
  recommendations: GapRecommendation[];
}

/**
 * Displays gap recommendations as follow-up action cards in the
 * dispute detail view. Users can prefill a new dispute or dismiss.
 */
export function GapRecommendations({ recommendations }: GapRecommendationsProps) {
  const { user } = useUser();
  const prefill = usePrefillMutation();
  const dismiss = useDismissGapMutation();

  const pending = recommendations.filter((r) => r.status === "pending");
  const other = recommendations.filter((r) => r.status !== "pending");

  if (recommendations.length === 0) return null;

  function handlePrefill(gapId: string) {
    if (!user?.id) return;
    prefill.mutate({
      gap_recommendation_id: gapId,
      actor_id: user.id,
      correlation_id: crypto.randomUUID(),
    });
  }

  function handleDismiss(gapId: string) {
    if (!user?.id) return;
    dismiss.mutate({ gapId, userId: user.id });
  }

  const mutationError = prefill.error || dismiss.error;

  return (
    <div className="rounded-card bg-white p-6 shadow-lg">
      <h3 className="mb-4 font-display text-lg font-bold text-navy">
        Cross-Bureau Recommendations
      </h3>

      {mutationError && (
        <div className="mb-4 rounded-lg bg-red-50 p-3 text-sm text-red-700" role="alert">
          {mutationError instanceof ApiError
            ? mutationError.message
            : "An unexpected error occurred"}
        </div>
      )}

      {pending.length > 0 && (
        <div className="space-y-3">
          {pending.map((gap) => (
            <GapCard
              key={gap.id}
              gap={gap}
              onPrefill={() => handlePrefill(gap.id)}
              onDismiss={() => handleDismiss(gap.id)}
              loading={prefill.isPending || dismiss.isPending}
            />
          ))}
        </div>
      )}

      {other.length > 0 && (
        <div className="mt-4">
          <p className="mb-2 text-xs font-medium uppercase text-gray-500">
            Previous Recommendations
          </p>
          <div className="space-y-2">
            {other.map((gap) => (
              <GapCard key={gap.id} gap={gap} loading={false} />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function GapCard({
  gap,
  onPrefill,
  onDismiss,
  loading,
}: {
  gap: GapRecommendation;
  onPrefill?: () => void;
  onDismiss?: () => void;
  loading: boolean;
}) {
  const isPending = gap.status === "pending";
  const statusColors: Record<string, string> = {
    pending: "bg-amber-100 text-amber-700",
    accepted: "bg-green-100 text-green-700",
    dismissed: "bg-gray-100 text-gray-500",
    prefilled: "bg-blue-100 text-blue-700",
  };

  return (
    <div className="rounded-xl border border-gray-200 p-4">
      <div className="flex items-start justify-between gap-3">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <span
              className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium ${statusColors[gap.status] ?? "bg-gray-100 text-gray-500"}`}
            >
              {gap.status}
            </span>
            <span className="text-xs text-gray-400">
              {formatGapType(gap.gap_type)}
            </span>
          </div>
          <p className="mt-1 text-sm font-medium text-gray-900 truncate">
            {gap.creditor_name}
          </p>
          <p className="text-xs text-gray-500">
            {formatBureau(gap.source_bureau)} &rarr;{" "}
            {formatBureau(gap.target_bureau)}
          </p>
          <div className="mt-1 flex items-center gap-3 text-xs text-gray-400">
            <span>
              Match: {Math.round(gap.match_score * 100)}%
            </span>
            <span>
              Priority: {gap.priority_score.toFixed(1)}
            </span>
          </div>
        </div>

        {isPending && onPrefill && onDismiss && (
          <div className="flex shrink-0 gap-2">
            <button
              onClick={onDismiss}
              disabled={loading}
              className="rounded-lg border border-gray-300 px-3 py-1.5 text-xs font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50 transition-colors"
              aria-label={`Dismiss gap for ${gap.creditor_name}`}
            >
              Dismiss
            </button>
            <button
              onClick={onPrefill}
              disabled={loading}
              className="rounded-lg bg-electric-blue px-3 py-1.5 text-xs font-medium text-white hover:bg-electric-blue-light disabled:opacity-50 transition-colors"
              aria-label={`File dispute at ${formatBureau(gap.target_bureau)} for ${gap.creditor_name}`}
            >
              File Dispute
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
