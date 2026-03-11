import { describe, it, expect, vi, beforeEach } from "vitest";
import { screen } from "@testing-library/react";
import { renderWithProviders } from "@/test/test-utils";
import ProfilePage from "../page";

// ─── Mocks ──────────────────────────────────────────────────────

vi.mock("next/navigation", () => ({
  useRouter: vi.fn(() => ({ push: vi.fn() })),
}));

vi.mock("@/hooks/use-scores", () => ({
  useLatestScores: vi.fn(),
}));

vi.mock("@/hooks/use-diagnostic", () => ({
  useDiagnostic: vi.fn(),
}));

vi.mock("@/hooks/use-accounts", () => ({
  useAccounts: vi.fn(),
}));

vi.mock("@/hooks/use-notifications", () => ({
  useNotifications: vi.fn(),
}));

vi.mock("@/hooks/use-disputes", () => ({
  useDisputeList: vi.fn(),
}));

vi.mock("@/hooks/use-paths", () => ({
  usePaths: vi.fn(),
}));

import { useLatestScores } from "@/hooks/use-scores";
import { useDiagnostic } from "@/hooks/use-diagnostic";
import { useAccounts } from "@/hooks/use-accounts";
import { useNotifications } from "@/hooks/use-notifications";
import { useDisputeList } from "@/hooks/use-disputes";
import { usePaths } from "@/hooks/use-paths";

const mockScores = vi.mocked(useLatestScores);
const mockDiagnostic = vi.mocked(useDiagnostic);
const mockAccounts = vi.mocked(useAccounts);
const mockNotifications = vi.mocked(useNotifications);
const mockDisputes = vi.mocked(useDisputeList);
const mockPaths = vi.mocked(usePaths);

function setAllLoaded() {
  mockScores.mockReturnValue({
    data: { scores: [{ score_value: 700, bureau: "equifax", scoring_model: "FICO® 8", score_date: "2026-03-01" }], total: 1 },
    isLoading: false,
  } as unknown as ReturnType<typeof useLatestScores>);

  mockDiagnostic.mockReturnValue({
    data: {
      user_id: "u-1",
      factors: [
        { factor_name: "payment_history", weight: 0.35, status: "good", contribution_estimate_low: 30, contribution_estimate_high: 50, specific_items: [], remediation_estimate_low: 0, remediation_estimate_high: 0, recommended_action: "", statistical_framing: "", data_source: "" },
        { factor_name: "credit_utilization", weight: 0.3, status: "needs_attention", contribution_estimate_low: 10, contribution_estimate_high: 20, specific_items: [], remediation_estimate_low: 15, remediation_estimate_high: 30, recommended_action: "", statistical_framing: "", data_source: "" },
        { factor_name: "credit_age", weight: 0.15, status: "good", contribution_estimate_low: 10, contribution_estimate_high: 15, specific_items: [], remediation_estimate_low: 0, remediation_estimate_high: 0, recommended_action: "", statistical_framing: "", data_source: "" },
        { factor_name: "credit_mix", weight: 0.1, status: "good", contribution_estimate_low: 5, contribution_estimate_high: 10, specific_items: [], remediation_estimate_low: 0, remediation_estimate_high: 0, recommended_action: "", statistical_framing: "", data_source: "" },
        { factor_name: "inquiries", weight: 0.1, status: "good", contribution_estimate_low: 5, contribution_estimate_high: 10, specific_items: [], remediation_estimate_low: 0, remediation_estimate_high: 0, recommended_action: "", statistical_framing: "", data_source: "" },
      ],
      overall_score_potential: 780,
      primary_drag_factor: "credit_utilization",
      ranked_actions: [],
      generated_at: "2026-03-01T00:00:00Z",
      expires_at: null,
    },
    isLoading: false,
  } as unknown as ReturnType<typeof useDiagnostic>);

  mockAccounts.mockReturnValue({
    data: {
      accounts: [
        { id: "a-1", user_id: "u-1", creditor_name: "Chase", account_type: "credit_card", account_number_last4: "4321", current_balance: 1000, credit_limit: 5000, monthly_payment: 100, payment_status: "current", date_opened: "2022-01-01", date_closed: null, last_payment_date: null, late_payments_30: 0, late_payments_60: 0, late_payments_90: 0, is_authorized_user: false, bureau: null, created_at: "", updated_at: "" },
      ],
      total: 1,
    },
    isLoading: false,
  } as unknown as ReturnType<typeof useAccounts>);

  mockNotifications.mockReturnValue({
    data: {
      notifications: [
        { id: "n-1", notification_type: "path_progress", channel: "in_app", title: "Step done", body: "Nice work", delivery_status: "delivered", delivered_at: null, read_at: null, metadata: null, created_at: new Date().toISOString() },
      ],
      total: 1,
    },
    isLoading: false,
  } as unknown as ReturnType<typeof useNotifications>);

  mockDisputes.mockReturnValue({
    data: { disputes: [{ instance_id: "d-1", dispute_id: "disp-1", bureau: "equifax", current_state: "identified", creditor_name: "BofA", response_due_at: null }], total: 1, correlation_id: "c-1" },
    isLoading: false,
  } as unknown as ReturnType<typeof useDisputeList>);

  mockPaths.mockReturnValue({
    data: { paths: [], total: 0 },
    isLoading: false,
  } as unknown as ReturnType<typeof usePaths>);
}

function setAllLoading() {
  const loading = { data: undefined, isLoading: true } as unknown as ReturnType<typeof useLatestScores>;
  mockScores.mockReturnValue(loading);
  mockDiagnostic.mockReturnValue(loading as unknown as ReturnType<typeof useDiagnostic>);
  mockAccounts.mockReturnValue(loading as unknown as ReturnType<typeof useAccounts>);
  mockNotifications.mockReturnValue(loading as unknown as ReturnType<typeof useNotifications>);
  mockDisputes.mockReturnValue(loading as unknown as ReturnType<typeof useDisputeList>);
  mockPaths.mockReturnValue(loading as unknown as ReturnType<typeof usePaths>);
}

function setAllEmpty() {
  mockScores.mockReturnValue({ data: { scores: [], total: 0 }, isLoading: false } as unknown as ReturnType<typeof useLatestScores>);
  mockDiagnostic.mockReturnValue({ data: { user_id: "", factors: [], overall_score_potential: 0, primary_drag_factor: "", ranked_actions: [], generated_at: "", expires_at: null }, isLoading: false } as unknown as ReturnType<typeof useDiagnostic>);
  mockAccounts.mockReturnValue({ data: { accounts: [], total: 0 }, isLoading: false } as unknown as ReturnType<typeof useAccounts>);
  mockNotifications.mockReturnValue({ data: { notifications: [], total: 0 }, isLoading: false } as unknown as ReturnType<typeof useNotifications>);
  mockDisputes.mockReturnValue({ data: { disputes: [], total: 0, correlation_id: "" }, isLoading: false } as unknown as ReturnType<typeof useDisputeList>);
  mockPaths.mockReturnValue({ data: { paths: [], total: 0 }, isLoading: false } as unknown as ReturnType<typeof usePaths>);
}

describe("ProfilePage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders all 5 sections when data loaded", () => {
    setAllLoaded();
    renderWithProviders(<ProfilePage />);

    expect(screen.getByText("Credit Builder")).toBeInTheDocument();
    expect(screen.getByText("Credit Diagnostic")).toBeInTheDocument();
    expect(screen.getByText("Credit Factors")).toBeInTheDocument();
    expect(screen.getByText("Credit Utilization")).toBeInTheDocument();
    expect(screen.getByText("Recent Alerts")).toBeInTheDocument();
  });

  it("shows loading skeletons when hooks are loading", () => {
    setAllLoading();
    const { container } = renderWithProviders(<ProfilePage />);

    const skeletons = container.querySelectorAll(".animate-pulse");
    expect(skeletons.length).toBeGreaterThan(0);
  });

  it("shows empty states when no data", () => {
    setAllEmpty();
    renderWithProviders(<ProfilePage />);

    expect(screen.getByText("Start building your credit")).toBeInTheDocument();
    expect(screen.getByText("Complete your credit profile to see factors")).toBeInTheDocument();
    expect(screen.getByText("Add your credit accounts to track utilization")).toBeInTheDocument();
    expect(screen.getByText("No recent alerts")).toBeInTheDocument();
  });
});
