import { describe, it, expect } from "vitest";
import { screen } from "@testing-library/react";
import { renderWithProviders } from "@/test/test-utils";
import { CreditFactorsSection } from "../credit-factors-section";
import type { FactorAssessmentResponse } from "@/lib/api-client";

const mockFactors: FactorAssessmentResponse[] = [
  {
    factor_name: "payment_history",
    weight: 0.35,
    status: "good",
    contribution_estimate_low: 30,
    contribution_estimate_high: 50,
    specific_items: [],
    remediation_estimate_low: 0,
    remediation_estimate_high: 0,
    recommended_action: "Keep it up",
    statistical_framing: "Top 20%",
    data_source: "credit_report",
  },
  {
    factor_name: "credit_utilization",
    weight: 0.3,
    status: "needs_attention",
    contribution_estimate_low: 10,
    contribution_estimate_high: 20,
    specific_items: [],
    remediation_estimate_low: 15,
    remediation_estimate_high: 30,
    recommended_action: "Pay down balances",
    statistical_framing: "Below average",
    data_source: "credit_report",
  },
  {
    factor_name: "credit_age",
    weight: 0.15,
    status: "good",
    contribution_estimate_low: 10,
    contribution_estimate_high: 15,
    specific_items: [],
    remediation_estimate_low: 0,
    remediation_estimate_high: 0,
    recommended_action: "Keep accounts open",
    statistical_framing: "Average",
    data_source: "credit_report",
  },
  {
    factor_name: "credit_mix",
    weight: 0.1,
    status: "critical",
    contribution_estimate_low: 2,
    contribution_estimate_high: 5,
    specific_items: [],
    remediation_estimate_low: 5,
    remediation_estimate_high: 15,
    recommended_action: "Diversify accounts",
    statistical_framing: "Below average",
    data_source: "credit_report",
  },
  {
    factor_name: "inquiries",
    weight: 0.1,
    status: "good",
    contribution_estimate_low: 5,
    contribution_estimate_high: 10,
    specific_items: [],
    remediation_estimate_low: 0,
    remediation_estimate_high: 0,
    recommended_action: "Limit applications",
    statistical_framing: "Good",
    data_source: "credit_report",
  },
];

describe("CreditFactorsSection", () => {
  it("maps factor status to correct grades and renders 5 rows", () => {
    renderWithProviders(
      <CreditFactorsSection factors={mockFactors} isLoading={false} />
    );

    expect(screen.getByText("Credit Factors")).toBeInTheDocument();
    expect(screen.getByText("Payment History")).toBeInTheDocument();
    expect(screen.getByText("Credit Usage")).toBeInTheDocument();
    expect(screen.getByText("Credit Age")).toBeInTheDocument();
    expect(screen.getByText("Account Mix")).toBeInTheDocument();
    expect(screen.getByText("Credit Inquiries")).toBeInTheDocument();

    // Grade mapping: good→A, needs_attention→C, critical→F
    const grades = screen.getAllByText(/^[ABCDF]$/);
    expect(grades).toHaveLength(5);
    expect(grades[0]).toHaveTextContent("A"); // payment_history: good
    expect(grades[1]).toHaveTextContent("C"); // credit_utilization: needs_attention
    expect(grades[2]).toHaveTextContent("A"); // credit_age: good
    expect(grades[3]).toHaveTextContent("F"); // credit_mix: critical
    expect(grades[4]).toHaveTextContent("A"); // inquiries: good
  });
});
