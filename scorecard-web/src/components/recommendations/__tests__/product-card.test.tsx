import { vi, describe, it, expect } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { ProductCard } from "../product-card";
import type { ProductRecommendation } from "@/lib/api-client";

function makeRec(
  overrides: Partial<ProductRecommendation> = {}
): ProductRecommendation {
  return {
    product: {
      id: "prod-1",
      issuer: "Chase",
      product_name: "Sapphire Preferred",
      product_type: "credit_card",
      category: "travel",
      data_confidence: "verified",
      preferred_scoring_model: null,
      preferred_bureau: null,
      min_fico_score: 700,
      min_income: null,
      max_utilization: null,
      max_dti: null,
      min_account_age_months: null,
      max_inquiries_12mo: null,
      special_requirements: null,
      annual_fee: 9500,
      signup_bonus_description: "60,000 points",
      is_active: true,
      last_verified_at: null,
      created_at: "2024-01-01T00:00:00Z",
      updated_at: "2024-01-01T00:00:00Z",
    },
    likelihood: 85,
    badge: "Outstanding",
    score_used: 750,
    scoring_model_used: "fico_8",
    was_fallback: false,
    criteria_breakdown: [
      {
        criterion: "credit_score",
        product_threshold: 700,
        user_value: 750,
        status: "pass",
        margin: 50,
      },
      {
        criterion: "utilization",
        product_threshold: 0.3,
        user_value: 0.1,
        status: "pass",
        margin: 0.2,
      },
    ],
    special_requirements: [],
    disqualifying_factors: [],
    ...overrides,
  };
}

describe("ProductCard", () => {
  it("renders product name and issuer", () => {
    render(<ProductCard recommendation={makeRec()} onApply={vi.fn()} isApplying={false} />);
    expect(screen.getByText("Sapphire Preferred")).toBeInTheDocument();
    expect(screen.getByText("Chase")).toBeInTheDocument();
  });

  it("shows correct badge level", () => {
    render(<ProductCard recommendation={makeRec()} onApply={vi.fn()} isApplying={false} />);
    expect(screen.getByText("Outstanding")).toBeInTheDocument();
    expect(screen.getByText("85% Match")).toBeInTheDocument();
  });

  it("criteria checklist renders pass/fail/unknown", () => {
    const rec = makeRec({
      criteria_breakdown: [
        { criterion: "credit_score", product_threshold: 700, user_value: 750, status: "pass", margin: 50 },
        { criterion: "utilization", product_threshold: 0.3, user_value: 0.5, status: "fail", margin: -0.2 },
        { criterion: "dti", product_threshold: null, user_value: null, status: "not_applicable", margin: null },
      ],
    });
    render(<ProductCard recommendation={rec} onApply={vi.fn()} isApplying={false} />);
    // pass and fail should be shown, not_applicable should be filtered
    expect(screen.getByText("credit score")).toBeInTheDocument();
    expect(screen.getByText("utilization")).toBeInTheDocument();
    // dti has not_applicable status — filtered out
    expect(screen.queryByText("dti")).not.toBeInTheDocument();
  });

  it("apply button calls handler", () => {
    const onApply = vi.fn();
    render(<ProductCard recommendation={makeRec()} onApply={onApply} isApplying={false} />);
    fireEvent.click(screen.getByText("Apply"));
    expect(onApply).toHaveBeenCalledWith("prod-1");
  });

  it("annual fee displays correctly (cents to dollars)", () => {
    render(<ProductCard recommendation={makeRec()} onApply={vi.fn()} isApplying={false} />);
    expect(screen.getByText("Annual Fee: $95")).toBeInTheDocument();
  });
});
