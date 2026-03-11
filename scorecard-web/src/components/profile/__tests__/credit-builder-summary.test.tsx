import { describe, it, expect } from "vitest";
import { screen } from "@testing-library/react";
import { renderWithProviders } from "@/test/test-utils";
import { CreditBuilderSummary } from "../credit-builder-summary";
import type { DisputeListItem, StepResponse } from "@/lib/api-client";

const mockDispute: DisputeListItem = {
  instance_id: "d-1",
  dispute_id: "dispute-1",
  bureau: "equifax",
  current_state: "letter_sent",
  creditor_name: "Capital One",
  error_type: null as unknown as undefined,
  response_due_at: null,
  created_at: "2026-01-01T00:00:00Z",
};

const mockStep: StepResponse = {
  id: "s-1",
  path_id: "p-1",
  step_order: 1,
  title: "Request goodwill adjustment",
  description: "Send a goodwill letter",
  action_type: "send_goodwill_letter",
  action_params: null,
  estimated_duration_days: 14,
  estimated_score_impact_low: 10,
  estimated_score_impact_high: 30,
  depends_on: null,
  status: "in_progress",
  verification_type: null,
  verification_notes: null,
  completed_at: null,
  compliance_status: "compliant",
  created_at: "2026-01-01T00:00:00Z",
};

describe("CreditBuilderSummary", () => {
  it("renders dispute and path step items with progress dots", () => {
    renderWithProviders(
      <CreditBuilderSummary
        disputes={[mockDispute]}
        pathSteps={[mockStep]}
        isLoading={false}
      />
    );

    expect(screen.getByText("Credit Builder")).toBeInTheDocument();
    expect(screen.getByText("Capital One")).toBeInTheDocument();
    expect(screen.getByText("Dispute")).toBeInTheDocument();
    expect(screen.getByText("Request goodwill adjustment")).toBeInTheDocument();
    expect(screen.getByText("Goodwill Letter")).toBeInTheDocument();
    expect(screen.getByText("Letter Sent")).toBeInTheDocument();
    expect(screen.getByText("In Progress")).toBeInTheDocument();
  });
});
