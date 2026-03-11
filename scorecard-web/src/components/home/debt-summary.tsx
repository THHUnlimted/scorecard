"use client";

import { toast } from "sonner";
import { UtilizationMeter } from "@/components/scores/utilization-meter";
import type { AccountResponse } from "@/lib/api-client";

interface DebtSummaryProps {
  accounts: AccountResponse[];
  isLoading: boolean;
}

const typeLabels: Record<string, string> = {
  credit_card: "Credit Cards",
  student_loan: "Student Loans",
  auto_loan: "Auto Loans",
  mortgage: "Mortgage",
  personal_loan: "Personal Loans",
  home_equity: "Home Equity",
  medical: "Medical",
  collection: "Collections",
  other: "Other",
};

export function DebtSummary({ accounts, isLoading }: DebtSummaryProps) {
  if (isLoading) {
    return (
      <div className="bg-white rounded-[18px] shadow-sm border border-black/[0.04] p-5">
        <div className="animate-pulse h-6 w-32 bg-gray-200 rounded mb-4" />
        <div className="animate-pulse h-4 w-full bg-gray-100 rounded mb-3" />
        <div className="animate-pulse h-4 w-2/3 bg-gray-100 rounded" />
      </div>
    );
  }

  const withBalance = accounts.filter((a) => (a.current_balance ?? 0) > 0);

  if (withBalance.length === 0) {
    return (
      <div className="bg-white rounded-[18px] shadow-sm border border-black/[0.04] p-5">
        <p className="text-sm text-[#888]">Add accounts to start tracking your debt</p>
      </div>
    );
  }

  const totalDebt = withBalance.reduce((sum, a) => sum + (a.current_balance ?? 0), 0);

  // Group by account_type with pre-aggregated sums
  const groups = new Map<string, { balance: number; limit: number }>();
  for (const acct of withBalance) {
    const type = acct.account_type;
    const group = groups.get(type) ?? { balance: 0, limit: 0 };
    group.balance += acct.current_balance ?? 0;
    group.limit += acct.credit_limit ?? 0;
    groups.set(type, group);
  }

  return (
    <div className="bg-white rounded-[18px] shadow-sm border border-black/[0.04] p-5">
      <div className="flex justify-between items-center mb-4">
        <span className="text-[16px] font-bold">Total Debt</span>
        <span className="font-display font-[800] text-[24px]">
          ${totalDebt.toLocaleString()}
        </span>
      </div>

      <div className="space-y-3">
        {Array.from(groups.entries()).map(([type, { balance, limit }]) => (
          <div key={type}>
            <div className="flex justify-between items-center mb-1.5">
              <span className="text-[13px] text-[#555]">
                {typeLabels[type] ?? type}
              </span>
              <span className="text-[13px] font-semibold">
                ${balance.toLocaleString()}
              </span>
            </div>
            {limit > 0 && (
              <UtilizationMeter used={balance} limit={limit} />
            )}
          </div>
        ))}
      </div>

      <button
        onClick={() => toast("Coming soon")}
        className="w-full mt-4 rounded-full bg-black px-6 py-3 text-sm font-semibold text-white transition-colors hover:bg-gray-800"
      >
        Build My Payoff Plan
      </button>
    </div>
  );
}
