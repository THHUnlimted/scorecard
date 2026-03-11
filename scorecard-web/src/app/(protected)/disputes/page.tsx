"use client";

import { useUser } from "@clerk/nextjs";
import Link from "next/link";
import { useDisputeList } from "@/hooks/use-disputes";
import { getStateDisplay, formatBureau } from "@/lib/dispute-states";
import { TimelineDot } from "@/components/shared/timeline";
import { LoadingSpinner } from "@/components/ui/loading-spinner";
import { ErrorDisplay } from "@/components/ui/error-display";
import { EmptyState } from "@/components/ui/empty-state";
import { FilingResources } from "@/components/disputes/filing-resources";

/**
 * Disputes list page — shows all disputes for the authenticated user.
 * Lives under (protected)/disputes/ per the locked decisions.
 */
export default function DisputesListPage() {
  const { isLoaded } = useUser();
  const {
    data,
    isPending,
    isError,
    error,
    refetch,
  } = useDisputeList();

  if (!isLoaded || isPending) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-8">
        <LoadingSpinner label="Loading disputes..." />
      </div>
    );
  }

  if (isError) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-8">
        <h1 className="mb-6 font-display text-2xl font-bold text-navy">
          Your Disputes
        </h1>
        <ErrorDisplay error={error} onRetry={() => refetch()} />
      </div>
    );
  }

  const disputes = data?.disputes ?? [];

  return (
    <div className="mx-auto max-w-2xl px-4 py-8">
      <h1 className="mb-6 font-display text-2xl font-bold text-navy">
        Your Disputes
      </h1>

      <div className="mb-6">
        <FilingResources />
      </div>

      {disputes.length === 0 ? (
        <EmptyState
          title="No disputes yet"
          description="When you identify items to dispute on your credit report, they will appear here."
        />
      ) : (
        <div className="space-y-3">
          {disputes.map((dispute) => {
            const display = getStateDisplay(dispute.current_state);
            return (
              <Link
                key={dispute.instance_id}
                href={`/disputes/${dispute.instance_id}`}
                className="block rounded-card bg-white p-5 shadow-lg transition-shadow hover:shadow-xl"
              >
                <div className="flex items-start gap-3">
                  <TimelineDot
                    variant={display.dotVariant}
                    colorClass={display.dotColor}
                    pulsing={!display.terminal}
                  />
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center justify-between gap-2">
                      <p className="text-sm font-semibold text-navy truncate">
                        {dispute.creditor_name ?? dispute.error_type ?? "Dispute"}
                      </p>
                      <span className="shrink-0 rounded-full bg-scorecard-bg px-2.5 py-0.5 text-xs font-medium text-gray-600">
                        {formatBureau(dispute.bureau)}
                      </span>
                    </div>
                    <div className="mt-1 flex items-center gap-2">
                      <span className="text-xs text-gray-500">
                        {display.label}
                      </span>
                      {dispute.response_due_at && !display.terminal && (
                        <DaysRemaining dueAt={dispute.response_due_at} />
                      )}
                    </div>
                    {dispute.created_at && (
                      <p className="mt-1 text-xs text-gray-400">
                        Filed{" "}
                        {new Date(dispute.created_at).toLocaleDateString(
                          "en-US",
                          { month: "short", day: "numeric", year: "numeric" }
                        )}
                      </p>
                    )}
                  </div>
                  <svg
                    className="h-5 w-5 shrink-0 text-gray-300"
                    viewBox="0 0 20 20"
                    fill="currentColor"
                    aria-hidden="true"
                  >
                    <path
                      fillRule="evenodd"
                      d="M7.21 14.77a.75.75 0 01.02-1.06L11.168 10 7.23 6.29a.75.75 0 111.04-1.08l4.5 4.25a.75.75 0 010 1.08l-4.5 4.25a.75.75 0 01-1.06-.02z"
                      clipRule="evenodd"
                    />
                  </svg>
                </div>
              </Link>
            );
          })}
        </div>
      )}
    </div>
  );
}

function DaysRemaining({ dueAt }: { dueAt: string }) {
  const diff = Math.ceil(
    (new Date(dueAt).getTime() - Date.now()) / (1000 * 60 * 60 * 24)
  );
  if (diff <= 0) {
    return <span className="text-xs font-medium text-red-600">Overdue</span>;
  }
  return (
    <span
      className={`text-xs font-medium ${diff <= 7 ? "text-red-500" : diff <= 15 ? "text-amber-600" : "text-gray-400"}`}
    >
      {diff}d left
    </span>
  );
}
