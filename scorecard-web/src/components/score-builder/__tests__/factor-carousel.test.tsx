import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { FactorCarousel } from "../factor-carousel";
import type { ApprovalFactor } from "@/lib/score-builder-data.mock";

const mockFactors: ApprovalFactor[] = [
  {
    name: "FICO Score",
    status: "Good",
    unit: "Score",
    approvalZoneMin: 670,
    approvalZoneMax: 850,
    gaugeMin: 300,
    gaugeMax: 850,
    percentile: 62,
    percentileText: "62% of approved applicants had a lower score",
  },
  {
    name: "Credit Utilization",
    status: "Fair",
    unit: "Utilization",
    approvalZoneMin: 0,
    approvalZoneMax: 30,
    gaugeMin: 0,
    gaugeMax: 100,
    percentile: 38,
    percentileText: "38% had lower utilization",
  },
];

const userValues = {
  "FICO Score": 650,
  "Credit Utilization": 45,
};

describe("FactorCarousel", () => {
  it("renders all factor cards and the tip card", () => {
    render(
      <FactorCarousel
        factors={mockFactors}
        tip="A helpful tip"
        userValues={userValues}
      />
    );
    expect(screen.getByText("FICO Score")).toBeInTheDocument();
    expect(screen.getByText("Credit Utilization")).toBeInTheDocument();
    expect(screen.getByText("A helpful tip")).toBeInTheDocument();
  });

  it("renders correct number of navigation dots (factors + tip)", () => {
    render(
      <FactorCarousel
        factors={mockFactors}
        tip="Tip text"
        userValues={userValues}
      />
    );
    // 2 factors + 1 tip = 3 dots
    const dots = screen.getAllByRole("tab");
    expect(dots).toHaveLength(3);
  });

  it("has carousel region with aria-label", () => {
    render(
      <FactorCarousel
        factors={mockFactors}
        tip="Tip"
        userValues={userValues}
      />
    );
    expect(screen.getByRole("region", { name: /factor carousel/i })).toBeInTheDocument();
  });
});
