import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { StepVerification } from "../step-verification";
import type { StepResponse } from "@/lib/api-client";

function makeStep(overrides: Partial<StepResponse> = {}): StepResponse {
  return {
    id: "step-1",
    path_id: "path-1",
    step_order: 1,
    title: "Test step",
    description: "Test",
    action_type: "pay_down_balance",
    action_params: {},
    estimated_duration_days: 30,
    estimated_score_impact_low: 10,
    estimated_score_impact_high: 20,
    status: "available",
    verification_type: null,
    verification_notes: null,
    depends_on: [],
    completed_at: null,
    compliance_status: "compliant",
    created_at: "2024-01-01T00:00:00Z",
    ...overrides,
  };
}

describe("StepVerification", () => {
  it("returns null when no verification_type", () => {
    const { container } = render(
      <StepVerification step={makeStep({ verification_type: null })} />
    );
    expect(container.firstChild).toBeNull();
  });

  it("shows Self-Reported label for self_reported type", () => {
    render(
      <StepVerification step={makeStep({ verification_type: "self_reported" })} />
    );
    expect(screen.getByText("Self-Reported")).toBeInTheDocument();
  });

  it("shows auto-verification note for score_check type", () => {
    render(
      <StepVerification step={makeStep({ verification_type: "score_check" })} />
    );
    expect(screen.getByText("Score Check")).toBeInTheDocument();
    expect(screen.getByText(/auto-verification/i)).toBeInTheDocument();
  });

  it("shows auto-verification note for account_update type", () => {
    render(
      <StepVerification step={makeStep({ verification_type: "account_update" })} />
    );
    expect(screen.getByText("Account Update")).toBeInTheDocument();
    expect(screen.getByText(/auto-verification/i)).toBeInTheDocument();
  });
});
