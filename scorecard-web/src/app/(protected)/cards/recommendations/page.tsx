"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { useProductRecommendations, useApplyProduct } from "@/hooks/use-products";
import { AdvertiserDisclosure } from "@/components/recommendations/advertiser-disclosure";
import {
  ProductFilterBar,
  type SortOption,
} from "@/components/recommendations/product-filter-bar";
import { ProductCard } from "@/components/recommendations/product-card";
import { ErrorDisplay } from "@/components/ui/error-display";
import type { ProductRecommendation } from "@/lib/api-client";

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
        // Sort non-null first, then alphabetically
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

  const { data, isLoading, error, refetch } = useProductRecommendations(
    category ? { category } : undefined
  );

  const applyMutation = useApplyProduct();

  const sorted = useMemo(
    () => sortRecommendations(data?.recommendations ?? [], sortBy),
    [data?.recommendations, sortBy]
  );

  const isEmpty = data && data.recommendations.length === 0;
  const hasNoScores = isEmpty && !category;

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
          <Link
            href="/credit-builder"
            className="mt-3 inline-block text-sm font-medium text-electric-blue hover:text-electric-blue-light"
          >
            Add credit info
          </Link>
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
        {sorted.map((rec) => (
          <ProductCard
            key={rec.product.id}
            recommendation={rec}
            onApply={(id) => applyMutation.mutate(id)}
            isApplying={
              applyMutation.isPending &&
              applyMutation.variables === rec.product.id
            }
          />
        ))}
      </div>
    </div>
  );
}
