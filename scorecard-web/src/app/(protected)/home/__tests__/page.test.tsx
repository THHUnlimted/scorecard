import { describe, it, expect, vi, beforeEach } from "vitest";
import { screen } from "@testing-library/react";
import { renderWithProviders, mockQueryResult } from "@/test/test-utils";
import HomePage from "../page";

// ─── Mocks ──────────────────────────────────────────────────────

vi.mock("next/navigation", () => ({
  useRouter: vi.fn(() => ({ push: vi.fn() })),
}));

vi.mock("@/hooks/use-scores", () => ({
  useLatestScores: vi.fn(),
}));

vi.mock("@/hooks/use-accounts", () => ({
  useAccounts: vi.fn(),
}));

vi.mock("@/hooks/use-paths", () => ({
  usePaths: vi.fn(),
}));

vi.mock("@/hooks/use-diagnostic", () => ({
  useDiagnostic: vi.fn(),
}));

vi.mock("sonner", () => ({
  toast: vi.fn(),
}));

import { useLatestScores } from "@/hooks/use-scores";
import { useAccounts } from "@/hooks/use-accounts";
import { usePaths } from "@/hooks/use-paths";
import { useDiagnostic } from "@/hooks/use-diagnostic";

const mockScores = vi.mocked(useLatestScores);
const mockAccounts = vi.mocked(useAccounts);
const mockPaths = vi.mocked(usePaths);
const mockDiagnostic = vi.mocked(useDiagnostic);

function setAllLoaded() {
  mockScores.mockReturnValue(mockQueryResult({
    scores: [
      { id: "s-1", user_id: "u-1", bureau: "transunion", scoring_model: "FICO\u00AE 8", score_value: 760, source: "capital_one", score_date: "2026-03-01", created_at: "" },
      { id: "s-2", user_id: "u-1", bureau: "equifax", scoring_model: "FICO\u00AE 8", score_value: 748, source: "capital_one", score_date: "2026-03-01", created_at: "" },
    ],
    total: 2,
  }) as ReturnType<typeof useLatestScores>);

  mockAccounts.mockReturnValue(mockQueryResult({
    accounts: [
      { id: "a-1", user_id: "u-1", creditor_name: "Chase", account_type: "credit_card", account_number_last4: "4321", current_balance: 3000, credit_limit: 10000, monthly_payment: 200, payment_status: "current", date_opened: "2022-01-01", date_closed: null, last_payment_date: null, late_payments_30: 0, late_payments_60: 0, late_payments_90: 0, is_authorized_user: false, bureau: null, created_at: "", updated_at: "" },
    ],
    total: 1,
  }) as ReturnType<typeof useAccounts>);

  mockPaths.mockReturnValue(mockQueryResult({
    paths: [{
      id: "p-1", user_id: "u-1", goal_type: "score_improvement", strategy: "balanced", title: "Balanced Path",
      description: "Improve your score", estimated_timeline_days: 90, estimated_score_impact_low: 20, estimated_score_impact_high: 40,
      tradeoffs: null, status: "active", financial_constraints: null, compliance_status: "passed",
      ai_model_used: null, ai_cost_estimate: null, generation_group_id: "g-1", created_at: "",
      steps: [
        { id: "st-1", path_id: "p-1", step_order: 1, title: "Pay down debt", description: "Reduce credit card balances", action_type: "pay_debt", action_params: null, estimated_duration_days: 30, estimated_score_impact_low: 10, estimated_score_impact_high: 20, depends_on: null, status: "completed", verification_type: null, verification_notes: null, completed_at: "2026-02-01", compliance_status: "passed", created_at: "" },
        { id: "st-2", path_id: "p-1", step_order: 2, title: "Dispute error", description: "File a dispute with Equifax", action_type: "dispute", action_params: null, estimated_duration_days: 45, estimated_score_impact_low: 5, estimated_score_impact_high: 15, depends_on: null, status: "available", verification_type: null, verification_notes: null, completed_at: null, compliance_status: "passed", created_at: "" },
      ],
    }],
    total: 1,
  }) as ReturnType<typeof usePaths>);

  mockDiagnostic.mockReturnValue(mockQueryResult({
    user_id: "u-1",
    factors: [
      { factor_name: "credit_utilization", weight: 0.3, status: "needs_attention", contribution_estimate_low: 10, contribution_estimate_high: 20, specific_items: [], remediation_estimate_low: 15, remediation_estimate_high: 30, recommended_action: "", statistical_framing: "", data_source: "" },
    ],
    primary_drag_factor: "credit_utilization",
    overall_score_potential: 780,
    ranked_actions: [],
    generated_at: "2026-03-01T00:00:00Z",
    expires_at: null,
  }) as ReturnType<typeof useDiagnostic>);
}

function setAllLoading() {
  const loading = mockQueryResult(undefined, true);
  mockScores.mockReturnValue(loading as ReturnType<typeof useLatestScores>);
  mockAccounts.mockReturnValue(loading as ReturnType<typeof useAccounts>);
  mockPaths.mockReturnValue(loading as ReturnType<typeof usePaths>);
  mockDiagnostic.mockReturnValue(loading as ReturnType<typeof useDiagnostic>);
}

function setAllEmpty() {
  mockScores.mockReturnValue(mockQueryResult({ scores: [], total: 0 }) as ReturnType<typeof useLatestScores>);
  mockAccounts.mockReturnValue(mockQueryResult({ accounts: [], total: 0 }) as ReturnType<typeof useAccounts>);
  mockPaths.mockReturnValue(mockQueryResult({ paths: [], total: 0 }) as ReturnType<typeof usePaths>);
  mockDiagnostic.mockReturnValue(mockQueryResult({ user_id: "", factors: [], primary_drag_factor: "", overall_score_potential: 0, ranked_actions: [], generated_at: "", expires_at: null }) as ReturnType<typeof useDiagnostic>);
}

describe("HomePage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders all sections when data loaded", () => {
    setAllLoaded();
    renderWithProviders(<HomePage />);

    // Bureau scores (tab labels + active bureau name)
    expect(screen.getAllByText("TransUnion").length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText("Equifax").length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText("Experian").length).toBeGreaterThanOrEqual(1);

    // Action heading
    expect(screen.getByText("Take action today")).toBeInTheDocument();

    // Action cards
    expect(screen.getByText("POTENTIAL SCORE BOOST")).toBeInTheDocument();
    expect(screen.getByText("RISK REDUCTION")).toBeInTheDocument();
    expect(screen.getByText("IDENTITY PROTECTION")).toBeInTheDocument();
    expect(screen.getByText("UPCOMING PAYMENT")).toBeInTheDocument();

    // Credit Manager chips
    expect(screen.getByText("Credit Manager")).toBeInTheDocument();

    // Opportunity cards
    expect(screen.getByText("POTENTIAL SAVING OPPORTUNITY")).toBeInTheDocument();
    expect(screen.getByText("POTENTIAL GRADE INCREASE")).toBeInTheDocument();

    // Debt Payoff
    expect(screen.getByText("Debt Payoff Planner")).toBeInTheDocument();
    expect(screen.getByText("Total Debt")).toBeInTheDocument();
  });

  it("shows loading skeletons when hooks are loading", () => {
    setAllLoading();
    const { container } = renderWithProviders(<HomePage />);

    const skeletons = container.querySelectorAll(".animate-pulse");
    expect(skeletons.length).toBeGreaterThan(0);
  });

  it("shows empty states when no data", () => {
    setAllEmpty();
    renderWithProviders(<HomePage />);

    expect(screen.getByText("Add accounts to start tracking your debt")).toBeInTheDocument();
    expect(screen.getByText("Start a credit improvement path to boost your score.")).toBeInTheDocument();
  });

  it("displays active path progress", () => {
    setAllLoaded();
    renderWithProviders(<HomePage />);

    expect(screen.getByText("1/2 actions")).toBeInTheDocument();
    expect(screen.getByText("File a dispute with Equifax")).toBeInTheDocument();
  });
});
