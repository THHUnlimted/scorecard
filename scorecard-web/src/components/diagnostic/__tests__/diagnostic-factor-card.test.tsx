import { vi, describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { DiagnosticFactorCard } from "../diagnostic-factor-card";
import type { FactorAssessmentResponse } from "@/lib/api-client";

const goodFactor: FactorAssessmentResponse = {
  factor_name: "credit_mix",
  weight: 0.1,
  status: "good",
  contribution_estimate_low: 0,
  contribution_estimate_high: 2,
  specific_items: [
    {
      account_id: null,
      creditor_name: "Account Types",
      description: "3 revolving + 1 installment — healthy mix",
      impact_estimate_low: 0,
      impact_estimate_high: 2,
      recommended_action: "No action needed",
    },
  ],
  remediation_estimate_low: 0,
  remediation_estimate_high: 3,
  recommended_action: "Your credit mix is healthy",
  statistical_framing: "Most consumers with excellent scores have 3+ account types",
  data_source: "community_data",
};

const criticalFactor: FactorAssessmentResponse = {
  factor_name: "credit_utilization",
  weight: 0.3,
  status: "critical",
  contribution_estimate_low: 15,
  contribution_estimate_high: 25,
  specific_items: [
    {
      account_id: "acct-001",
      creditor_name: "Chase Sapphire",
      description: "Utilization at 78%",
      impact_estimate_low: 10,
      impact_estimate_high: 18,
      recommended_action: "Pay down balance",
    },
  ],
  remediation_estimate_low: 20,
  remediation_estimate_high: 35,
  recommended_action: "Pay down highest-utilization cards first",
  statistical_framing: "78% of consumers with 750+ keep utilization below 10%",
  data_source: "community_data",
};

const needsAttentionFactor: FactorAssessmentResponse = {
  ...goodFactor,
  factor_name: "payment_history",
  weight: 0.35,
  status: "needs_attention",
};

const emptyItemsFactor: FactorAssessmentResponse = {
  ...goodFactor,
  specific_items: [],
};

describe("DiagnosticFactorCard", () => {
  it("renders factor name and weight percentage", () => {
    render(
      <DiagnosticFactorCard factor={goodFactor} isSelected={false} onSelect={() => {}} />
    );
    expect(screen.getByText("Credit Mix · 10%")).toBeInTheDocument();
  });

  it("renders good status badge with correct colors", () => {
    render(
      <DiagnosticFactorCard factor={goodFactor} isSelected={false} onSelect={() => {}} />
    );
    const badge = screen.getByTestId("status-badge");
    expect(badge).toHaveTextContent("Good");
    expect(badge.className).toContain("bg-[#d4edda]");
    expect(badge.className).toContain("text-[#155724]");
  });

  it("renders needs_attention badge with correct colors", () => {
    render(
      <DiagnosticFactorCard factor={needsAttentionFactor} isSelected={false} onSelect={() => {}} />
    );
    const badge = screen.getByTestId("status-badge");
    expect(badge).toHaveTextContent("Needs Attention");
    expect(badge.className).toContain("bg-[#fff3cd]");
    expect(badge.className).toContain("text-[#856404]");
  });

  it("renders critical badge with correct colors", () => {
    render(
      <DiagnosticFactorCard factor={criticalFactor} isSelected={false} onSelect={() => {}} />
    );
    const badge = screen.getByTestId("status-badge");
    expect(badge).toHaveTextContent("Critical");
    expect(badge.className).toContain("bg-[#f8d7da]");
    expect(badge.className).toContain("text-[#721c24]");
  });

  it("renders impact range in font-display font-black", () => {
    render(
      <DiagnosticFactorCard factor={criticalFactor} isSelected={false} onSelect={() => {}} />
    );
    const impact = screen.getByText("+15 to +25 pts");
    expect(impact.className).toContain("font-display");
    expect(impact.className).toContain("font-black");
  });

  it("renders first specific item creditor and description", () => {
    render(
      <DiagnosticFactorCard factor={criticalFactor} isSelected={false} onSelect={() => {}} />
    );
    expect(screen.getByText("Chase Sapphire")).toBeInTheDocument();
    expect(screen.getByText("Utilization at 78%")).toBeInTheDocument();
  });

  it("renders Fix this CTA", () => {
    render(
      <DiagnosticFactorCard factor={goodFactor} isSelected={false} onSelect={() => {}} />
    );
    expect(screen.getByText("Fix this →")).toBeInTheDocument();
  });

  it("handles empty specific_items gracefully", () => {
    render(
      <DiagnosticFactorCard factor={emptyItemsFactor} isSelected={false} onSelect={() => {}} />
    );
    // Should still render the card without error
    expect(screen.getByText("Credit Mix · 10%")).toBeInTheDocument();
    expect(screen.queryByText("Account Types")).not.toBeInTheDocument();
  });

  it("applies selected border when isSelected is true", () => {
    render(
      <DiagnosticFactorCard factor={goodFactor} isSelected={true} onSelect={() => {}} />
    );
    const button = screen.getByRole("button");
    expect(button.className).toContain("border-electric-blue");
  });

  it("calls onSelect when clicked", async () => {
    const onSelect = vi.fn();
    render(
      <DiagnosticFactorCard factor={goodFactor} isSelected={false} onSelect={onSelect} />
    );
    await userEvent.click(screen.getByRole("button"));
    expect(onSelect).toHaveBeenCalledOnce();
  });
});
