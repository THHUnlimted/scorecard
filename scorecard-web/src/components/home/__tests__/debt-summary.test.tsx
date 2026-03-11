import { describe, it, expect, vi } from "vitest";
import { screen } from "@testing-library/react";
import { renderWithProviders, userEvent } from "@/test/test-utils";
import { DebtSummary } from "../debt-summary";
import { toast } from "sonner";
import type { AccountResponse } from "@/lib/api-client";

vi.mock("sonner", () => ({
  toast: vi.fn(),
}));

const baseAccount: AccountResponse = {
  id: "a-1",
  user_id: "u-1",
  creditor_name: "Chase",
  account_type: "credit_card",
  account_number_last4: "4321",
  current_balance: 5000,
  credit_limit: 10000,
  monthly_payment: 200,
  payment_status: "current",
  date_opened: "2022-01-01",
  date_closed: null,
  last_payment_date: null,
  late_payments_30: 0,
  late_payments_60: 0,
  late_payments_90: 0,
  is_authorized_user: false,
  bureau: null,
  created_at: "",
  updated_at: "",
};

describe("DebtSummary", () => {
  it("shows total debt sum", () => {
    const accounts: AccountResponse[] = [
      { ...baseAccount, id: "a-1", current_balance: 5000 },
      { ...baseAccount, id: "a-2", current_balance: 3000, account_type: "student_loan", credit_limit: null },
    ];

    renderWithProviders(<DebtSummary accounts={accounts} isLoading={false} />);

    expect(screen.getByText("Total Debt")).toBeInTheDocument();
    expect(screen.getByText("$8,000")).toBeInTheDocument();
  });

  it("groups accounts by type", () => {
    const accounts: AccountResponse[] = [
      { ...baseAccount, id: "a-1", current_balance: 5000, account_type: "credit_card" },
      { ...baseAccount, id: "a-2", current_balance: 20000, account_type: "student_loan", credit_limit: null },
    ];

    renderWithProviders(<DebtSummary accounts={accounts} isLoading={false} />);

    expect(screen.getByText("Credit Cards")).toBeInTheDocument();
    expect(screen.getByText("Student Loans")).toBeInTheDocument();
    expect(screen.getByText("$5,000")).toBeInTheDocument();
    expect(screen.getByText("$20,000")).toBeInTheDocument();
  });

  it("shows UtilizationMeter for accounts with credit_limit", () => {
    const accounts: AccountResponse[] = [
      { ...baseAccount, id: "a-1", current_balance: 3000, credit_limit: 10000 },
    ];

    const { container } = renderWithProviders(<DebtSummary accounts={accounts} isLoading={false} />);

    const meter = container.querySelector("[role='meter']");
    expect(meter).toBeInTheDocument();
  });

  it("shows empty state", () => {
    renderWithProviders(<DebtSummary accounts={[]} isLoading={false} />);

    expect(screen.getByText("Add accounts to start tracking your debt")).toBeInTheDocument();
  });

  it("shows loading skeleton", () => {
    const { container } = renderWithProviders(<DebtSummary accounts={[]} isLoading={true} />);

    const skeletons = container.querySelectorAll(".animate-pulse");
    expect(skeletons.length).toBeGreaterThan(0);
  });

  it("shows payoff plan CTA with toast", async () => {
    const user = userEvent.setup();
    const accounts: AccountResponse[] = [
      { ...baseAccount, id: "a-1", current_balance: 5000 },
    ];

    renderWithProviders(<DebtSummary accounts={accounts} isLoading={false} />);

    await user.click(screen.getByText("Build My Payoff Plan"));
    expect(toast).toHaveBeenCalledWith("Coming soon");
  });
});
