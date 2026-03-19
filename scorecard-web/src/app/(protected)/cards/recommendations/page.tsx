"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { useProductRecommendations, useApplyProduct } from "@/hooks/use-products";
import { useCreateScore } from "@/hooks/use-scores";
import type { Bureau, ScoringModel } from "@/lib/enums";
import { useOutcomes } from "@/hooks/use-outcomes";
import { AdvertiserDisclosure } from "@/components/recommendations/advertiser-disclosure";
import {
  ProductFilterBar,
  type SortOption,
} from "@/components/recommendations/product-filter-bar";
import { ProductCard } from "@/components/recommendations/product-card";
import { OutcomeSheet } from "@/components/recommendations/outcome-sheet";
import { ErrorDisplay } from "@/components/ui/error-display";
import { SCORING_MODELS, BUREAUS } from "@/lib/score-sources";
import type { ProductRecommendation, OutcomeResponse } from "@/lib/api-client";

function sortRecommendations(
  recs: ProductRecommendation[],
  sortBy: SortOption
): ProductRecommendation[] {
  const sorted = [...recs];
  switch (sortBy) {
    case "best_match":
      return sorted.sort((a, b) => b.likelihood - a.likelihood);
    case "lowest_fee":
      return sorted.sort((a, b) => a.product.annual_fee - b.product.annual_fee);
    case "highest_bonus":
      return sorted.sort((a, b) => {
        const aBonus = a.product.signup_bonus_description ?? "";
        const bBonus = b.product.signup_bonus_description ?? "";
        if (aBonus && !bBonus) return -1;
        if (!aBonus && bBonus) return 1;
        return bBonus.localeCompare(aBonus);
      });
    default:
      return sorted;
  }
}

export default function RecommendationsPage() {
  const [category, setCategory] = useState("");
  const [sortBy, setSortBy] = useState<SortOption>("best_match");
  const [outcomeProduct, setOutcomeProduct] = useState<{ id: string; name: string } | null>(null);

  // Inline score adder state
  const [showScoreForm, setShowScoreForm] = useState(false);
  const [newScore, setNewScore] = useState("");
  const [newModel, setNewModel] = useState<ScoringModel>("fico_8");
  const [newBureau, setNewBureau] = useState<Bureau>("transunion");
  const createScore = useCreateScore();

  const scoreVal = Number(newScore);
  const scoreInRange = newScore !== "" && scoreVal >= 300 && scoreVal <= 850;

  const handleAddScore = () => {
    if (!scoreInRange) return;
    createScore.mutate(
      { score_value: scoreVal, scoring_model: newModel, bureau: newBureau, source: "manual_entry" },
      {
        onSuccess: () => {
          setNewScore("");
          setShowScoreForm(false);
        },
      }
    );
  };

  const { data, isLoading, error, refetch } = useProductRecommendations(
    category ? { category } : undefined
  );

  const { data: outcomesData } = useOutcomes();

  const applyMutation = useApplyProduct();

  const sorted = useMemo(
    () => sortRecommendations(data?.recommendations ?? [], sortBy),
    [data?.recommendations, sortBy]
  );

  const outcomeLookup = useMemo(() => {
    const map = new Map<string, OutcomeResponse>();
    if (outcomesData?.items) {
      for (const item of outcomesData.items) {
        map.set(item.product_id, item);
      }
    }
    return map;
  }, [outcomesData?.items]);

  const isEmpty = data && data.recommendations.length === 0;
  const hasNoScores = isEmpty && !category;

  function handleApply(productId: string, productName: string) {
    applyMutation.mutate(productId, {
      onSuccess: () => {
        setOutcomeProduct({ id: productId, name: productName });
      },
    });
  }

  // Loading
  if (isLoading) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-8 space-y-4">
        {[1, 2, 3].map((i) => (
          <div
            key={i}
            className="h-48 animate-pulse rounded-card bg-gray-200"
          />
        ))}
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

  return (
    <div className="mx-auto max-w-2xl px-4 py-8 space-y-6">
      <AdvertiserDisclosure />

      {/* Inline score adder */}
      <div className="rounded-card bg-white shadow-sm border border-black/[0.04] overflow-hidden">
        <button
          onClick={() => setShowScoreForm(!showScoreForm)}
          className="flex w-full items-center justify-between px-4 py-3 text-left"
        >
          <div className="flex items-center gap-2">
            <svg className="h-4 w-4 text-electric-blue" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 4.5v15m7.5-7.5h-15" />
            </svg>
            <span className="text-sm font-semibold text-navy">Update Your Score</span>
          </div>
          <svg
            className={`h-4 w-4 text-gray-400 transition-transform ${showScoreForm ? "rotate-180" : ""}`}
            fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}
          >
            <path strokeLinecap="round" strokeLinejoin="round" d="m19.5 8.25-7.5 7.5-7.5-7.5" />
          </svg>
        </button>

        {showScoreForm && (
          <div className="border-t border-black/[0.04] px-4 py-4 space-y-3">
            <p className="text-xs text-gray-500">
              Add or update a credit score to refresh your recommendations.
            </p>
            <div className="grid grid-cols-3 gap-2">
              <div>
                <label className="mb-1 block text-xs text-gray-500">Score</label>
                <input
                  type="number"
                  min={300}
                  max={850}
                  placeholder="300–850"
                  value={newScore}
                  onChange={(e) => setNewScore(e.target.value)}
                  className="w-full rounded-lg border border-gray-200 px-3 py-2 text-sm focus:border-electric-blue focus:outline-none focus:ring-1 focus:ring-electric-blue/40"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs text-gray-500">Model</label>
                <select
                  value={newModel}
                  onChange={(e) => setNewModel(e.target.value as ScoringModel)}
                  className="w-full rounded-lg border border-gray-200 px-3 py-2 text-sm focus:border-electric-blue focus:outline-none focus:ring-1 focus:ring-electric-blue/40"
                >
                  {SCORING_MODELS.map((m) => (
                    <option key={m.value} value={m.value}>{m.label}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs text-gray-500">Bureau</label>
                <select
                  value={newBureau}
                  onChange={(e) => setNewBureau(e.target.value as Bureau)}
                  className="w-full rounded-lg border border-gray-200 px-3 py-2 text-sm focus:border-electric-blue focus:outline-none focus:ring-1 focus:ring-electric-blue/40"
                >
                  {BUREAUS.map((b) => (
                    <option key={b.value} value={b.value}>{b.label}</option>
                  ))}
                </select>
              </div>
            </div>
            <button
              onClick={handleAddScore}
              disabled={!scoreInRange || createScore.isPending}
              className="w-full rounded-lg bg-electric-blue py-2.5 text-sm font-semibold text-white transition-colors hover:bg-electric-blue-light disabled:opacity-40"
            >
              {createScore.isPending ? (
                <span className="flex items-center justify-center gap-2">
                  <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/30 border-t-white" />
                  Saving...
                </span>
              ) : (
                "Save Score & Refresh"
              )}
            </button>
          </div>
        )}
      </div>

      <ProductFilterBar
        selectedCategory={category}
        onCategoryChange={setCategory}
        sortBy={sortBy}
        onSortChange={setSortBy}
      />

      {hasNoScores && (
        <div className="rounded-card bg-white p-8 text-center shadow">
          <p className="text-sm text-gray-600">
            Add your credit information to see personalized recommendations.
          </p>
          <div className="mt-4 flex items-center justify-center gap-3">
            <Link
              href="/profile#import"
              className="inline-flex items-center gap-1.5 rounded-lg bg-electric-blue px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-electric-blue-light transition-colors"
            >
              <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor" className="w-4 h-4">
                <path strokeLinecap="round" strokeLinejoin="round" d="M3 16.5v2.25A2.25 2.25 0 0 0 5.25 21h13.5A2.25 2.25 0 0 0 21 18.75V16.5m-13.5-9L12 3m0 0 4.5 4.5M12 3v13.5" />
              </svg>
              Upload Report
            </Link>
            <Link
              href="/profile#accounts"
              className="inline-flex items-center gap-1.5 rounded-lg border border-gray-200 bg-white px-4 py-2 text-sm font-medium text-gray-700 shadow-sm hover:bg-gray-50 transition-colors"
            >
              <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor" className="w-4 h-4">
                <path strokeLinecap="round" strokeLinejoin="round" d="m16.862 4.487 1.687-1.688a1.875 1.875 0 1 1 2.652 2.652L10.582 16.07a4.5 4.5 0 0 1-1.897 1.13L6 18l.8-2.685a4.5 4.5 0 0 1 1.13-1.897l8.932-8.931Zm0 0L19.5 7.125M18 14v4.75A2.25 2.25 0 0 1 15.75 21H5.25A2.25 2.25 0 0 1 3 18.75V8.25A2.25 2.25 0 0 1 5.25 6H10" />
              </svg>
              Enter Manually
            </Link>
          </div>
        </div>
      )}

      {!hasNoScores && isEmpty && (
        <div className="rounded-card bg-white p-8 text-center shadow">
          <p className="text-sm text-gray-600">
            No matching products found. Try a different category.
          </p>
        </div>
      )}

      <div className="space-y-4">
        {sorted.map((rec) => {
          const existing = outcomeLookup.get(rec.product.id);
          return (
            <ProductCard
              key={rec.product.id}
              recommendation={rec}
              onApply={(id) => handleApply(id, rec.product.product_name)}
              isApplying={
                applyMutation.isPending &&
                applyMutation.variables === rec.product.id
              }
              existingOutcome={
                existing
                  ? {
                      outcome: existing.outcome,
                      credit_line_amount: existing.credit_line_amount,
                    }
                  : null
              }
            />
          );
        })}
      </div>

      {outcomeProduct && (
        <OutcomeSheet
          productId={outcomeProduct.id}
          productName={outcomeProduct.name}
          onClose={() => setOutcomeProduct(null)}
        />
      )}
    </div>
  );
}
