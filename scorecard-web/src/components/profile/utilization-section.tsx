import { UtilizationMeter } from "@/components/scores/utilization-meter";
import type { AccountResponse } from "@/lib/api-client";

interface UtilizationSectionProps {
  accounts: AccountResponse[];
  isLoading: boolean;
}

function getPercentageColor(pct: number): string {
  if (pct <= 30) return "text-[#88CC44]";
  if (pct <= 50) return "text-[#DDAA00]";
  return "text-[#DD4444]";
}

export function UtilizationSection({
  accounts,
  isLoading,
}: UtilizationSectionProps) {
  if (isLoading) {
    return (
      <div>
        <div className="animate-pulse h-7 w-44 bg-gray-200 rounded mt-6 mb-3.5" />
        <div className="bg-white rounded-[18px] shadow-sm border border-black/[0.04] p-5">
          <div className="animate-pulse h-3 bg-gray-200 rounded w-full mb-3" />
          <div className="animate-pulse h-3 bg-gray-100 rounded w-2/3 mb-3" />
          <div className="animate-pulse h-3 bg-gray-100 rounded w-1/2" />
        </div>
      </div>
    );
  }

  const creditCards = accounts.filter((a) => a.account_type === "credit_card");
  const totalUsed = creditCards.reduce((sum, a) => sum + (a.current_balance ?? 0), 0);
  const totalLimit = creditCards.reduce((sum, a) => sum + (a.credit_limit ?? 0), 0);
  const overallPct = totalLimit > 0 ? Math.round((totalUsed / totalLimit) * 100) : 0;

  if (creditCards.length === 0) {
    return (
      <div>
        <h2 className="font-display font-[800] text-[24px] mt-6 mb-3.5">
          Credit Utilization
        </h2>
        <p className="text-sm text-[#888]">
          Add your credit accounts to track utilization
        </p>
      </div>
    );
  }

  return (
    <div>
      <h2 className="font-display font-[800] text-[24px] mt-6 mb-3.5">
        Credit Utilization
      </h2>
      <div className="bg-white rounded-[18px] shadow-sm border border-black/[0.04] p-5">
        <div className="flex justify-between items-center mb-2">
          <span className="text-sm font-semibold text-[#333]">
            ${totalUsed.toLocaleString()} / ${totalLimit.toLocaleString()}
          </span>
          <span className={`text-sm font-bold ${getPercentageColor(overallPct)}`}>
            {overallPct}%
          </span>
        </div>
        <UtilizationMeter used={totalUsed} limit={totalLimit} />
        <p className="text-xs text-[#888] mt-1.5">
          Experts recommend keeping utilization below 30%
        </p>

        {creditCards.length > 0 && (
          <>
            <hr className="my-4 border-[#f0f0f0]" />
            <div className="space-y-3">
              {creditCards.map((card) => {
                const balance = card.current_balance ?? 0;
                const limit = card.credit_limit ?? 0;
                const last4 = card.account_number_last4;
                return (
                  <div key={card.id}>
                    <div className="flex justify-between items-center mb-1">
                      <span className="text-[13px] text-[#555]">
                        {card.creditor_name}
                        {last4 ? ` ••${last4}` : ""}
                      </span>
                      <span className="text-[13px] text-[#555]">
                        ${balance.toLocaleString()} / ${limit.toLocaleString()}
                      </span>
                    </div>
                    <UtilizationMeter used={balance} limit={limit} />
                  </div>
                );
              })}
            </div>
          </>
        )}
      </div>
    </div>
  );
}
