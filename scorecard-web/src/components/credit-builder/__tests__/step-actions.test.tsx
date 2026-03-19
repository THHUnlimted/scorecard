import { describe, it, expect, vi } from "vitest";
import { screen } from "@testing-library/react";
import { renderWithProviders } from "@/test/test-utils";
import { StepActions } from "../step-actions";
import type { StepResponse } from "@/lib/api-client";
import type { StepStatus } from "@/lib/enums";

// Mock the hooks used by StepActions
vi.mock("@/hooks/use-paths", () => ({
  useStartStep: () => ({ mutate: vi.fn(), isPending: false }),
  useCompleteStep: () => ({ mutate: vi.fn(), isPending: false }),
  useFailStep: () => ({ mutate: vi.fn(), isPending: false }),
}));

vi.mock("@/lib/format", () => ({
  formatDate: (d: string) => d,
}));

function makeStep(overrides: Partial<StepResponse> = {}): StepResponse {
  return {
    id: "step-1",
    path_id: "path-1",
    step_order: 1,
    title: "Pay down balance",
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

const onFailed = vi.fn();

describe("StepActions", () => {
  it("renders Start button for available status", () => {
    renderWithProviders(
      <StepActions step={makeStep({ status: "available" })} pathId="path-1" onFailed={onFailed} />
    );
    expect(screen.getByRole("button", { name: /start this step/i })).toBeInTheDocument();
  });

  it("renders Complete and Report buttons for in_progress status", () => {
    renderWithProviders(
      <StepActions step={makeStep({ status: "in_progress" })} pathId="path-1" onFailed={onFailed} />
    );
    expect(screen.getByRole("button", { name: /mark step as complete/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /report an issue/i })).toBeInTheDocument();
  });

  it("renders checkmark and date for completed status", () => {
    renderWithProviders(
      <StepActions
        step={makeStep({ status: "completed", completed_at: "2024-06-01T00:00:00Z" })}
        pathId="path-1"
        onFailed={onFailed}
      />
    );
    expect(screen.getByText(/completed/i)).toBeInTheDocument();
  });

  it("renders failed text for failed status", () => {
    renderWithProviders(
      <StepActions step={makeStep({ status: "failed" })} pathId="path-1" onFailed={onFailed} />
    );
    expect(screen.getByText(/failed/i)).toBeInTheDocument();
  });

  it("renders lock icon for locked status", () => {
    renderWithProviders(
      <StepActions step={makeStep({ status: "locked" })} pathId="path-1" onFailed={onFailed} />
    );
    expect(screen.getByText(/locked/i)).toBeInTheDocument();
  });

  it("renders Skipped for skipped status", () => {
    renderWithProviders(
      <StepActions step={makeStep({ status: "skipped" })} pathId="path-1" onFailed={onFailed} />
    );
    expect(screen.getByText("Skipped")).toBeInTheDocument();
  });

  it("renders raw status text for unknown status", () => {
    renderWithProviders(
      <StepActions step={makeStep({ status: "custom_status" as StepStatus })} pathId="path-1" onFailed={onFailed} />
    );
    expect(screen.getByText("custom_status")).toBeInTheDocument();
  });
});
