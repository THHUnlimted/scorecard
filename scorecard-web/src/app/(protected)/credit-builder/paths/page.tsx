"use client";

import { useRouter } from "next/navigation";
import { usePaths } from "@/hooks/use-paths";
import { usePathStore } from "@/stores/use-path-store";
import { getStrategyDisplay } from "@/lib/path-helpers";
import { ErrorDisplay } from "@/components/ui/error-display";
import { EmptyState } from "@/components/ui/empty-state";
import type { PathResponse } from "@/lib/api-client";

export default function PathSelectionPage() {
  const router = useRouter();
  const { data, isPending, isError, error, refetch } = usePaths();
  const { activePathId, setActivePathId } = usePathStore();

  if (isPending) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-8">
        <PageHeader />
        <div className="space-y-4">
          {[0, 1, 2].map((i) => (
            <div
              key={i}
              className="h-48 animate-pulse rounded-card bg-gray-200"
            />
          ))}
        </div>
      </div>
    );
  }

  if (isError) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-8">
        <PageHeader />
        <ErrorDisplay error={error} onRetry={() => refetch()} />
      </div>
    );
  }

  const paths = data?.paths ?? [];

  if (paths.length === 0) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-8">
        <PageHeader />
        <EmptyState
          title="No paths generated yet"
          description="Add your accounts and scores first, then generate improvement paths."
        />
      </div>
    );
  }

  function handleActivate(path: PathResponse) {
    setActivePathId(path.id);
    router.push(`/credit-builder/paths/${path.id}`);
  }

  return (
    <div className="mx-auto max-w-2xl px-4 py-8">
      <PageHeader />
      <div className="space-y-4">
        {paths.map((path) => {
          const strategy = getStrategyDisplay(path.strategy);
          const isActive = activePathId === path.id;
          const timelineMonths = Math.ceil(path.estimated_timeline_days / 30);

          return (
            <div
              key={path.id}
              className={`rounded-card bg-white p-5 shadow-lg transition-shadow hover:shadow-xl ${
                isActive ? `border-2 ${strategy.accentBorder}` : "border border-gray-100"
              }`}
            >
              <div className="flex items-start gap-3">
                <div
                  className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-full ${strategy.color}`}
                >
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
                      d={strategy.iconPath}
                    />
                  </svg>
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span
                      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ${strategy.color}`}
                    >
                      {strategy.label}
                    </span>
                    {isActive && (
                      <span className="inline-flex items-center rounded-full bg-green-100 px-2.5 py-0.5 text-xs font-semibold text-green-700">
                        Active
                      </span>
                    )}
                  </div>
                  <h3 className="mt-2 text-sm font-semibold text-navy">
                    {path.title}
                  </h3>
                  <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-gray-500">
                    <span>
                      {timelineMonths === 1
                        ? "~1 month"
                        : `~${timelineMonths} months`}
                    </span>
                    <span>
                      +{path.estimated_score_impact_low} to +
                      {path.estimated_score_impact_high} points
                    </span>
                    <span>{path.steps.length} steps</span>
                  </div>
                  {path.tradeoffs && (
                    <p className="mt-2 text-xs italic text-gray-400">
                      {path.tradeoffs}
                    </p>
                  )}
                  {!isActive && (
                    <button
                      onClick={() => handleActivate(path)}
                      className="mt-3 rounded-full bg-electric-blue px-4 py-1.5 text-sm font-medium text-white transition-colors hover:bg-electric-blue-light"
                      aria-label={`Activate ${strategy.label} path`}
                    >
                      Activate
                    </button>
                  )}
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function PageHeader() {
  return (
    <div className="mb-6">
      <h1 className="font-display text-2xl font-bold text-navy">
        Credit Builder
      </h1>
      <p className="mt-1 text-sm text-gray-500">Choose your path</p>
    </div>
  );
}
