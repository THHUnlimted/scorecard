import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { StepCard } from "../step-card";
import type { StepResponse } from "@/lib/api-client";

function makeStep(overrides: Partial<StepResponse> = {}): StepResponse {
  return {
    id: "step-1",
    path_id: "path-1",
    step_order: 1,
    title: "Pay down Chase balance",
    description: "Reduce utilization",
    action_type: "pay_down_balance",
    action_params: { amount: 500 },
    estimated_duration_days: 30,
    estimated_score_impact_low: 15,
    estimated_score_impact_high: 30,
    status: "available",
    verification_type: "account_update",
    verification_notes: null,
    depends_on: [],
    completed_at: null,
    compliance_status: "compliant",
    created_at: "2024-01-01T00:00:00Z",
    ...overrides,
  };
}

describe("StepCard", () => {
  it("renders the step title", () => {
    render(<StepCard step={makeStep()} pathId="path-1" isNextAvailable={false} />);
    expect(screen.getByText("Pay down Chase balance")).toBeInTheDocument();
  });

  it("renders the status badge", () => {
    render(<StepCard step={makeStep({ status: "completed" })} pathId="path-1" isNextAvailable={false} />);
    expect(screen.getByText("Completed")).toBeInTheDocument();
  });

  it("applies ring highlight when isNextAvailable", () => {
    const { container } = render(
      <StepCard step={makeStep()} pathId="path-1" isNextAvailable={true} />
    );
    const link = container.querySelector("a");
    expect(link?.className).toContain("ring-2");
  });

  it("renders score impact range", () => {
    render(<StepCard step={makeStep()} pathId="path-1" isNextAvailable={false} />);
    expect(screen.getByText("+15 to +30 pts")).toBeInTheDocument();
  });
});
