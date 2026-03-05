"use client";

import { useRef, useState, useCallback, useEffect } from "react";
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

function sortFactors(
  factors: FactorAssessmentResponse[],
  primaryDrag: string
): FactorAssessmentResponse[] {
  return [...factors].sort((a, b) => {
    if (a.factor_name === primaryDrag) return -1;
    if (b.factor_name === primaryDrag) return 1;
    return 0;
  });
}

export default function DiagnosticPage() {
  const { data: report, isLoading, error, refetch } = useDiagnostic();
  const { data: latestScores } = useLatestScores();
  const refreshMutation = useDiagnosticRefresh();
  const activePathId = usePathStore((s) => s.activePathId);
  const { selectedFactor, setSelectedFactor } = useDiagnosticStore();

  const scrollRef = useRef<HTMLDivElement>(null);
  const [activeIndex, setActiveIndex] = useState(0);

  const totalItems = report?.factors.length ?? 0;

  const handleScroll = useCallback(() => {
    const el = scrollRef.current;
    if (!el) return;
    const cardWidth = 264;
    const index = Math.round(el.scrollLeft / cardWidth);
    setActiveIndex(Math.min(index, totalItems - 1));
  }, [totalItems]);

  useEffect(() => {
    const el = scrollRef.current;
    if (!el) return;
    el.addEventListener("scroll", handleScroll, { passive: true });
    return () => el.removeEventListener("scroll", handleScroll);
  }, [handleScroll]);

  function scrollToIndex(index: number) {
    const el = scrollRef.current;
    if (!el) return;
    el.scrollTo({ left: index * 264, behavior: "smooth" });
  }

  const currentScore =
    latestScores?.scores?.[0]?.score_value ?? 0;

  // Loading
  if (isLoading) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-8">
        <div className="space-y-4">
          {[1, 2, 3].map((i) => (
            <div
              key={i}
              className="h-32 animate-pulse rounded-card bg-gray-200"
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
  const sortedFactors = sortFactors(report.factors, report.primary_drag_factor);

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

      {/* Factor carousel */}
      <div>
        <div
          ref={scrollRef}
          className="flex gap-3 overflow-x-auto scroll-smooth snap-x snap-mandatory pb-3 scrollbar-hide"
          role="region"
          aria-label="Diagnostic factor carousel"
        >
          {sortedFactors.map((factor) => (
            <DiagnosticFactorCard
              key={factor.factor_name}
              factor={factor}
              isSelected={selectedFactor === factor.factor_name}
              onSelect={() => setSelectedFactor(factor.factor_name)}
            />
          ))}
        </div>

        {/* Dot navigation */}
        {totalItems > 0 && (
          <div
            className="mt-2 flex items-center justify-center gap-1.5"
            role="tablist"
            aria-label="Carousel navigation"
          >
            {Array.from({ length: totalItems }, (_, i) => (
              <button
                key={i}
                onClick={() => scrollToIndex(i)}
                className={`rounded-full transition-all ${
                  i === activeIndex
                    ? "h-2 w-[22px] bg-electric-blue"
                    : "h-2 w-2 bg-gray-300"
                }`}
                role="tab"
                aria-selected={i === activeIndex}
                aria-label={`Go to factor ${i + 1}`}
              />
            ))}
          </div>
        )}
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
        See cards you&apos;re likely approved for →
      </Link>
    </div>
  );
}
