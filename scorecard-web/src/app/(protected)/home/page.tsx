"use client";

import { useState } from "react";
import { useLatestScores } from "@/hooks/use-scores";
import { useAccounts } from "@/hooks/use-accounts";
import { usePaths } from "@/hooks/use-paths";
import { useDiagnostic } from "@/hooks/use-diagnostic";
import { BureauScoreStrip } from "@/components/scores/bureau-score-strip";
import { AddScoreSheet } from "@/components/scores/add-score-sheet";
import {
  ActionCards,
  CreditManagerChips,
  OpportunityCards,
  DebtSummary,
} from "@/components/home";

const bureauOrder = ["transunion", "equifax", "experian"] as const;

const scoringModelDisplay: Record<string, string> = {
  fico_2: "FICO\u00AE 2",
  fico_4: "FICO\u00AE 4",
  fico_5: "FICO\u00AE 5",
  fico_8: "FICO\u00AE 8",
  fico_auto_8: "FICO\u00AE Auto 8",
  fico_bankcard_8: "FICO\u00AE Bankcard 8",
  vantage_3: "VantageScore 3.0",
  vantage_4: "VantageScore 4.0",
};

export default function HomePage() {
  const [addScoreBureau, setAddScoreBureau] = useState<
    "transunion" | "equifax" | "experian" | null
  >(null);

  const scores = useLatestScores();
  const accounts = useAccounts();
  const paths = usePaths("active");
  const diagnostic = useDiagnostic();

  // Map ScoreResponse[] → BureauScore[] for the 3 bureaus
  const scoreList = scores.data?.scores ?? [];
  const bureauScores = bureauOrder.map((bureau) => {
    const match = scoreList.find((s) => s.bureau === bureau);
    return {
      bureau,
      score: match?.score_value ?? null,
      model: match?.scoring_model
        ? (scoringModelDisplay[match.scoring_model] ?? match.scoring_model)
        : "FICO\u00AE 8",
      updatedLabel: match?.score_date ? `Updated ${match.score_date}` : "No data yet",
    };
  });

  // Active path data
  const steps = paths.data?.paths?.[0]?.steps ?? [];
  const completedSteps = steps.filter((s) => s.status === "completed").length;
  const topStep =
    steps.find((s) => s.status === "in_progress" || s.status === "available") ?? null;

  // Diagnostic data
  const factors = diagnostic.data?.factors ?? [];
  const worstFactor = diagnostic.data?.primary_drag_factor ?? null;
  const criticalFactorCount = factors.filter(
    (f) => f.status === "critical" || f.status === "needs_attention"
  ).length;

  const accountList = accounts.data?.accounts ?? [];

  return (
    <div className="space-y-6 max-w-2xl mx-auto px-4 pt-2 pb-24">
      <BureauScoreStrip scores={bureauScores} onAddScore={setAddScoreBureau} />

      <h2 className="font-display font-[800] text-[34px]">Take action today</h2>

      <ActionCards
        topStepDescription={topStep?.description ?? null}
        pathProgress={
          steps.length > 0
            ? { completed: completedSteps, total: steps.length }
            : null
        }
        worstFactor={worstFactor}
        criticalFactorCount={criticalFactorCount}
        isLoading={paths.isLoading || diagnostic.isLoading}
      />

      <CreditManagerChips />

      <OpportunityCards />

      <h2 className="font-display font-[800] text-[20px]">Debt Payoff Planner</h2>

      <DebtSummary accounts={accountList} isLoading={accounts.isLoading} />

      {addScoreBureau && (
        <AddScoreSheet
          bureau={addScoreBureau}
          onClose={() => setAddScoreBureau(null)}
        />
      )}
    </div>
  );
}
