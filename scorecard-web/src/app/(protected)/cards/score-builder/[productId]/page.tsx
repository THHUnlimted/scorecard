"use client";

import { use } from "react";
import { useLatestScores } from "@/hooks/use-scores";
import { useAccounts } from "@/hooks/use-accounts";
import { products } from "@/lib/score-builder-data.mock";
import { ErrorDisplay } from "@/components/ui/error-display";
import { HeroCard } from "@/components/score-builder/hero-card";
import { ScoreGoal } from "@/components/score-builder/score-goal";
import { FactorCarousel } from "@/components/score-builder/factor-carousel";
import { SimulationDisclaimer } from "@/components/credit-builder/simulation-disclaimer";

interface PageProps {
  params: Promise<{ productId: string }>;
}

export default function ScoreBuilderPage({ params }: PageProps) {
  const { productId } = use(params);
  const scoresQuery = useLatestScores();
  const accountsQuery = useAccounts();

  const product = products[productId];

  if (!product) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-8">
        <ErrorDisplay
          error={new Error(`Product "${productId}" not found`)}
        />
      </div>
    );
  }

  const isLoading = scoresQuery.isPending || accountsQuery.isPending;
  const hasError = scoresQuery.isError || accountsQuery.isError;

  if (isLoading) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-8">
        <div className="h-48 animate-pulse rounded-card bg-gray-200" />
        <div className="mt-4 h-20 animate-pulse rounded-card bg-gray-200" />
        <div className="mt-4 flex gap-3">
          {[0, 1, 2].map((i) => (
            <div
              key={i}
              className="h-40 w-64 shrink-0 animate-pulse rounded-card bg-gray-200"
            />
          ))}
        </div>
      </div>
    );
  }

  if (hasError) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-8">
        <ErrorDisplay
          error={scoresQuery.error || accountsQuery.error}
          onRetry={() => {
            scoresQuery.refetch();
            accountsQuery.refetch();
          }}
        />
      </div>
    );
  }

  // Get user's current FICO 8 score (or first available)
  const scores = scoresQuery.data?.scores ?? [];
  const ficoScore = scores.find(
    (s) => s.scoring_model.toLowerCase().includes("fico") && s.scoring_model.includes("8")
  );
  const currentScore = ficoScore?.score_value ?? scores[0]?.score_value ?? 0;

  // Compute utilization from accounts
  const accounts = accountsQuery.data?.accounts ?? [];
  const totalBalance = accounts.reduce(
    (sum, a) => sum + (a.current_balance ?? 0),
    0
  );
  const totalLimit = accounts.reduce(
    (sum, a) => sum + (a.credit_limit ?? 0),
    0
  );
  const utilization = totalLimit > 0 ? (totalBalance / totalLimit) * 100 : 0;

  // Build user values map for factor gauge positioning
  const userValues: Record<string, number> = {
    "FICO Score": currentScore,
    "Credit Utilization": utilization,
    // Placeholders for data we don't yet have from the API
    "Annual Income": 60000,
    "DTI Ratio": 25,
    "Account Age": 4,
  };

  return (
    <div className="mx-auto max-w-2xl px-4 py-8">
      {/* Sample data disclaimer */}
      <SimulationDisclaimer
        text="Some factors shown use sample data and do not reflect your actual financial profile. Income, DTI ratio, and account age values are estimated."
      />

      {/* Hero card */}
      <HeroCard
        brand={product.brand}
        name={product.name}
        approvalLevel={product.approvalLevel}
        offerUrl={product.offerUrl}
      />

      {/* Score goal strip */}
      <div className="mt-4">
        <ScoreGoal
          currentScore={currentScore}
          targetScore={product.targetScore}
          scoringModel={product.scoringModel}
        />
      </div>

      {/* Factor carousel */}
      <div className="mt-6">
        <h2 className="mb-3 text-sm font-semibold text-navy">
          Approval Factors
        </h2>
        <FactorCarousel
          factors={product.factors}
          tip={product.tip}
          userValues={userValues}
        />
      </div>
    </div>
  );
}
