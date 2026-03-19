import { describe, it, expect } from "vitest";
import { screen } from "@testing-library/react";
import { renderWithProviders } from "@/test/test-utils";
import { UtilizationSection } from "../utilization-section";
import type { AccountResponse } from "@/lib/api-client";

const baseAccount: AccountResponse = {
  id: "a-1",
  user_id: "u-1",
  creditor_name: "Chase",
  account_type: "credit_card",
  account_number_last4: "4321",
  current_balance: 1500,
  credit_limit: 5000,
  monthly_payment: 100,
  payment_status: "current",
  date_opened: "2022-01-01",
  date_closed: null,
  last_payment_date: "2026-02-15",
  late_payments_30: 0,
  late_payments_60: 0,
  late_payments_90: 0,
  is_authorized_user: false,
  bureau: "equifax",
  created_at: "2022-01-01T00:00:00Z",
  updated_at: "2026-02-15T00:00:00Z",
};

const mockAccounts: AccountResponse[] = [
  baseAccount,
  {
    ...baseAccount,
    id: "a-2",
    creditor_name: "Amex",
    account_number_last4: "9999",
    current_balance: 500,
    credit_limit: 10000,
  },
  // Non-credit-card should be filtered out
  {
    ...baseAccount,
    id: "a-3",
    creditor_name: "Auto Loan",
    account_type: "personal_loan",
    current_balance: 15000,
    credit_limit: null,
  },
];

describe("UtilizationSection", () => {
  it("computes overall utilization from credit card accounts", () => {
    renderWithProviders(
      <UtilizationSection accounts={mockAccounts} isLoading={false} />
    );

    expect(screen.getByText("Credit Utilization")).toBeInTheDocument();
    // Total: $2,000 / $15,000 = 13%
    expect(screen.getByText("$2,000 / $15,000")).toBeInTheDocument();
    expect(screen.getByText("13%")).toBeInTheDocument();
    // Per-card breakdown
    expect(screen.getByText(/Chase/)).toBeInTheDocument();
    expect(screen.getByText(/Amex/)).toBeInTheDocument();
    // Auto Loan should not appear
    expect(screen.queryByText(/Auto Loan/)).not.toBeInTheDocument();
    // Expert tip
    expect(screen.getByText(/below 30%/)).toBeInTheDocument();
  });
});
