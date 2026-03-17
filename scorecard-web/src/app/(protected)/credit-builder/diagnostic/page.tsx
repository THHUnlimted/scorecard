"use client";

import Link from "next/link";
import { useDiagnostic, useDiagnosticRefresh } from "@/hooks/use-diagnostic";
import { useLatestScores } from "@/hooks/use-scores";
import { usePathStore } from "@/stores/use-path-store";
import { useDiagnosticStore } from "@/stores/use-diagnostic-store";
import { DiagnosticHeader } from "@/components/diagnostic/diagnostic-header";
import { DiagnosticFactorCard } from "@/components/diagnostic/diagnostic-factor-card";
import { NextActionCard } from "@/components/diagnostic/next-action-card";
import { ErrorDisplay } from "@/components/ui/error-display";
import type { FactorAssessmentResponse } from "@/lib/api-client";

/** Max absolute gain for a factor */
function maxGain(f: FactorAssessmentResponse): number {
  return Math.max(
    Math.abs(f.contribution_estimate_high),
    Math.abs(f.contribution_estimate_low)
  );
}

/** Sort by point gain descending; zero-gain factors sink to bottom (green / healthy) */
function sortAndFilterFactors(
  factors: FactorAssessmentResponse[]
): FactorAssessmentResponse[] {
  return [...factors].sort((a, b) => maxGain(b) - maxGain(a));
}

export default function DiagnosticPage() {
  const { data: report, isLoading, error, refetch } = useDiagnostic();
  const { data: latestScores } = useLatestScores();
  const refreshMutation = useDiagnosticRefresh();
  const activePathId = usePathStore((s) => s.activePathId);
  const { selectedFactor, setSelectedFactor } = useDiagnosticStore();

  const currentScore = latestScores?.scores?.[0]?.score_value ?? 0;

  // Loading
  if (isLoading) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-8">
        <div className="space-y-4">
          {[1, 2, 3].map((i) => (
            <div
              key={i}
              className="h-16 animate-pulse rounded-2xl bg-gray-200"
            />
          ))}
        </div>
      </div>
    );
  }

  // Error
  if (error) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-8">
        <ErrorDisplay error={error} onRetry={() => refetch()} />
      </div>
    );
  }

  if (!report) return null;

  const isMockData = report.user_id === "mock";
  const sortedFactors = sortAndFilterFactors(report.factors);

  return (
    <div className="mx-auto max-w-2xl px-4 py-8 space-y-6">
      <DiagnosticHeader
        currentScore={currentScore}
        scorePotential={report.overall_score_potential}
        generatedAt={report.generated_at}
        expiresAt={report.expires_at}
        onRefresh={() => refreshMutation.mutate()}
        isRefreshing={refreshMutation.isPending}
        isMockData={isMockData}
      />

      {/* Factor cards — z-stacked accordion */}
      <div className="relative">
        {sortedFactors.map((factor, i) => (
          <div
            key={factor.factor_name}
            className="relative"
            style={{
              zIndex:
                selectedFactor === factor.factor_name
                  ? 20
                  : sortedFactors.length - i,
              marginTop: i === 0 ? 0 : -10,
            }}
          >
            <DiagnosticFactorCard
              factor={factor}
              isSelected={selectedFactor === factor.factor_name}
              onSelect={() =>
                setSelectedFactor(
                  selectedFactor === factor.factor_name
                    ? ""
                    : factor.factor_name
                )
              }
            />
          </div>
        ))}
      </div>

      <NextActionCard
        action={report.ranked_actions[0] ?? ""}
        hasActivePath={!!activePathId}
        primaryDragFactor={report.primary_drag_factor}
      />

      <Link
        href="/cards/recommendations"
        className="block text-center text-sm font-medium text-electric-blue hover:text-electric-blue-light"
      >
        See cards you&apos;re likely approved for &rarr;
      </Link>
    </div>
  );
}
