import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { FactorCard } from "../factor-card";
import type { ApprovalFactor } from "@/lib/score-builder-data.mock";

const mockFactor: ApprovalFactor = {
  name: "FICO Score",
  status: "Good",
  unit: "Score",
  approvalZoneMin: 670,
  approvalZoneMax: 850,
  gaugeMin: 300,
  gaugeMax: 850,
  percentile: 62,
  percentileText: "62% of approved applicants had a lower score",
};

describe("FactorCard", () => {
  it("renders factor name", () => {
    render(<FactorCard factor={mockFactor} userValue={650} />);
    expect(screen.getByText("FICO Score")).toBeInTheDocument();
  });

  it("renders status badge", () => {
    render(<FactorCard factor={mockFactor} userValue={650} />);
    expect(screen.getByText("Good")).toBeInTheDocument();
  });

  it("renders percentile text", () => {
    render(<FactorCard factor={mockFactor} userValue={650} />);
    expect(screen.getByText("62% of approved applicants had a lower score")).toBeInTheDocument();
  });
});
