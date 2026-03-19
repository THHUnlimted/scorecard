"use client";

import { use, useMemo } from "react";
import { useProduct, useProductRecommendations } from "@/hooks/use-products";
import { useLatestScores } from "@/hooks/use-scores";
import { useAccounts } from "@/hooks/use-accounts";
import { ErrorDisplay } from "@/components/ui/error-display";
import { HeroCard } from "@/components/score-builder/hero-card";
import { ScoreGoal } from "@/components/score-builder/score-goal";
import { FactorCarousel } from "@/components/score-builder/factor-carousel";
import { formatScoringModel, formatEnumLabel } from "@/lib/format";
import { SimulationDisclaimer } from "@/components/credit-builder/simulation-disclaimer";
import type { ApprovalFactor } from "@/lib/score-builder-data.mock";
import type { ProductRecommendation } from "@/lib/api-client";

interface PageProps {
  params: Promise<{ productId: string }>;
}

/** Map a criterion status to a factor gauge status label */
function criterionStatusToFactorStatus(
  status: string,
  margin: number | null | undefined
): "Strong" | "Good" | "Fair" | "Weak" {
  if (status === "pass") {
    if (margin != null && margin > 30) return "Strong";
    return "Good";
  }
  if (status === "fail") {
    if (margin != null && margin < -30) return "Weak";
    return "Fair";
  }
  return "Fair";
}

/** Build gauge config for each criterion type */
function criterionToFactor(
  criterion: string,
  productThreshold: number | null | undefined,
  userValue: number | null | undefined,
  status: string,
  margin: number | null | undefined
): ApprovalFactor | null {
  const factorStatus = criterionStatusToFactorStatus(status, margin);

  switch (criterion) {
    case "credit_score":
      return {
        name: "FICO Score",
        status: factorStatus,
        unit: "Score",
        approvalZoneMin: productThreshold ?? 670,
        approvalZoneMax: 850,
        gaugeMin: 300,
        gaugeMax: 850,
        percentile: Math.min(99, Math.max(1, Math.round(((userValue ?? 0) - 300) / 5.5))),
        percentileText: `Your score is ${userValue ?? "unknown"}`,
      };
    case "utilization":
      return {
        name: "Credit Utilization",
        status: factorStatus,
        unit: "Utilization %",
        approvalZoneMin: 0,
        approvalZoneMax: (productThreshold ?? 0.3) * 100,
        gaugeMin: 0,
        gaugeMax: 100,
        percentile: userValue != null ? Math.max(1, Math.round(100 - userValue * 100)) : 50,
        percentileText: userValue != null
          ? `Your utilization is ${Math.round(userValue * 100)}%`
          : "Utilization data unavailable",
      };
    case "dti":
      return {
        name: "DTI Ratio",
        status: factorStatus,
        unit: "Ratio %",
        approvalZoneMin: 0,
        approvalZoneMax: (productThreshold ?? 0.45) * 100,
        gaugeMin: 0,
        gaugeMax: 100,
        percentile: userValue != null ? Math.max(1, Math.round(100 - userValue * 100)) : 50,
        percentileText: userValue != null
          ? `Your DTI is ${Math.round(userValue * 100)}%`
          : "DTI data unavailable",
      };
    case "account_age":
      return {
        name: "Account Age",
        status: factorStatus,
        unit: "Months",
        approvalZoneMin: productThreshold ?? 12,
        approvalZoneMax: 360,
        gaugeMin: 0,
        gaugeMax: 360,
        percentile: userValue != null ? Math.min(99, Math.max(1, Math.round(userValue / 3.6))) : 50,
        percentileText: userValue != null
          ? `Avg account age: ${Math.round(userValue)} months`
          : "Account age data unavailable",
      };
    case "inquiries":
      return {
        name: "Recent Inquiries",
        status: factorStatus,
        unit: "Count",
        approvalZoneMin: 0,
        approvalZoneMax: productThreshold ?? 5,
        gaugeMin: 0,
        gaugeMax: 15,
        percentile: userValue != null ? Math.max(1, Math.round(100 - (userValue / 15) * 100)) : 50,
        percentileText: userValue != null
          ? `${Math.round(userValue)} recent inquiries`
          : "Inquiry data unavailable",
      };
    default:
      return null;
  }
}

/** Convert a recommendation's criteria breakdown into ApprovalFactor[] */
function buildFactors(rec: ProductRecommendation): ApprovalFactor[] {
  const factors: ApprovalFactor[] = [];
  for (const c of rec.criteria_breakdown) {
    if (c.status === "not_applicable") continue;
    const factor = criterionToFactor(
      c.criterion,
      c.product_threshold,
      c.user_value,
      c.status,
      c.margin
    );
    if (factor) factors.push(factor);
  }
  return factors;
}

/** Build user values map from criteria breakdown */
function buildUserValues(rec: ProductRecommendation): Record<string, number> {
  const values: Record<string, number> = {};
  for (const c of rec.criteria_breakdown) {
    if (c.user_value == null) continue;
    switch (c.criterion) {
      case "credit_score":
        values["FICO Score"] = c.user_value;
        break;
      case "utilization":
        values["Credit Utilization"] = c.user_value * 100;
        break;
      case "dti":
        values["DTI Ratio"] = c.user_value * 100;
        break;
      case "account_age":
        values["Account Age"] = c.user_value;
        break;
      case "inquiries":
        values["Recent Inquiries"] = c.user_value;
        break;
    }
  }
  return values;
}

export default function ScoreBuilderPage({ params }: PageProps) {
  const { productId } = use(params);

  const productQuery = useProduct(productId);
  const recsQuery = useProductRecommendations();
  const scoresQuery = useLatestScores();
  const accountsQuery = useAccounts();

  const isLoading =
    productQuery.isPending || recsQuery.isPending || scoresQuery.isPending || accountsQuery.isPending;

  // Find this product's recommendation from the full list
  const recommendation = useMemo(() => {
    if (!recsQuery.data?.recommendations) return null;
    return recsQuery.data.recommendations.find((r) => r.product.id === productId) ?? null;
  }, [recsQuery.data?.recommendations, productId]);

  const factors = useMemo(
    () => (recommendation ? buildFactors(recommendation) : []),
    [recommendation]
  );

  const userValues = useMemo(
    () => (recommendation ? buildUserValues(recommendation) : {}),
    [recommendation]
  );

  // Get user's current FICO 8 score
  const scores = scoresQuery.data?.scores ?? [];
  const ficoScore = scores.find(
    (s) => s.scoring_model.toLowerCase().includes("fico") && s.scoring_model.includes("8")
  );
  const currentScore = ficoScore?.score_value ?? scores[0]?.score_value ?? 0;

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

  if (productQuery.isError) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-8">
        <ErrorDisplay
          error={productQuery.error}
          onRetry={() => productQuery.refetch()}
        />
      </div>
    );
  }

  const product = productQuery.data;

  if (!product) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-8">
        <ErrorDisplay error={new Error("Product not found")} />
      </div>
    );
  }

  const badge = (recommendation?.badge ?? "Fair") as
    | "Outstanding"
    | "Very Good"
    | "Good"
    | "Fair";

  const targetScore = product.min_fico_score ?? 700;
  const scoringModel = product.preferred_scoring_model ?? "FICO 8";

  const tip = recommendation
    ? recommendation.likelihood >= 70
      ? "You're in a strong position for this card. Consider applying when you have no other recent hard inquiries."
      : recommendation.likelihood >= 50
        ? "You're close to the approval zone. Focus on the criteria marked Fair or Weak below to improve your odds."
        : "This card may be a stretch right now. Focus on building your credit profile before applying."
    : "Add your credit scores to see personalized approval factors.";

  return (
    <div className="mx-auto max-w-2xl px-4 py-8">
      <SimulationDisclaimer
        text="Approval factors are estimates based on community-reported data and your credit profile. Actual issuer decisions may vary."
      />

      {/* Hero card */}
      <HeroCard
        brand={product.issuer}
        name={product.product_name}
        approvalLevel={badge}
        offerUrl="#"
      />

      {/* Score goal strip */}
      <div className="mt-4">
        <ScoreGoal
          currentScore={currentScore}
          targetScore={targetScore}
          scoringModel={formatScoringModel(scoringModel)}
        />
      </div>

      {/* Match likelihood */}
      {recommendation && (
        <div className="mt-4 rounded-card bg-white p-4 shadow-lg">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-gray-600">
              Approval Likelihood
            </span>
            <span className="font-display text-xl font-bold text-electric-blue">
              {recommendation.likelihood}%
            </span>
          </div>
          <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-gray-200">
            <div
              className="h-full rounded-full bg-gradient-to-r from-electric-blue to-green-400 transition-all duration-500"
              style={{ width: `${recommendation.likelihood}%` }}
            />
          </div>
          {recommendation.was_fallback && (
            <p className="mt-1 text-[10px] text-amber-600">
              Score model fallback applied — your exact scoring model was not available
            </p>
          )}
        </div>
      )}

      {/* Factor carousel */}
      {factors.length > 0 && (
        <div className="mt-6">
          <h2 className="mb-3 text-sm font-semibold text-navy">
            Approval Factors
          </h2>
          <FactorCarousel
            factors={factors}
            tip={tip}
            userValues={userValues}
          />
        </div>
      )}

      {/* Special requirements */}
      {recommendation && recommendation.special_requirements.length > 0 && (
        <div className="mt-6">
          <h2 className="mb-3 text-sm font-semibold text-navy">
            Special Requirements
          </h2>
          <div className="space-y-2">
            {recommendation.special_requirements.map((req) => (
              <div
                key={req.requirement_key}
                className="rounded-card bg-white p-3 shadow"
              >
                <div className="flex items-center gap-2">
                  <span
                    className={`text-sm ${
                      req.status === "pass"
                        ? "text-green-500"
                        : req.status === "fail"
                          ? "text-red-500"
                          : "text-amber-500"
                    }`}
                  >
                    {req.status === "pass" ? "✓" : req.status === "fail" ? "✗" : "ℹ"}
                  </span>
                  <span className="text-sm text-gray-700">{req.description}</span>
                </div>
                {req.detail && (
                  <p className="mt-1 pl-6 text-xs text-gray-500">{req.detail}</p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Product details */}
      <div className="mt-6 rounded-card bg-white p-4 shadow-lg">
        <h2 className="mb-3 text-sm font-semibold text-navy">Card Details</h2>
        <dl className="space-y-2 text-sm">
          <div className="flex justify-between">
            <dt className="text-gray-500">Annual Fee</dt>
            <dd className="font-medium text-gray-900">
              {product.annual_fee === 0 ? "$0" : `$${(product.annual_fee / 100).toFixed(0)}`}
            </dd>
          </div>
          <div className="flex justify-between">
            <dt className="text-gray-500">Category</dt>
            <dd className="font-medium capitalize text-gray-900">
              {formatEnumLabel(product.category)}
            </dd>
          </div>
          {product.signup_bonus_description && (
            <div className="flex justify-between gap-4">
              <dt className="shrink-0 text-gray-500">Sign-up Bonus</dt>
              <dd className="text-right font-medium text-electric-blue">
                {product.signup_bonus_description}
              </dd>
            </div>
          )}
        </dl>
      </div>
    </div>
  );
}
