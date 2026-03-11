import { CreditFactorRow } from "@/components/scores/credit-factor-row";
import type { FactorAssessmentResponse } from "@/lib/api-client";

interface CreditFactorsSectionProps {
  factors: FactorAssessmentResponse[];
  isLoading: boolean;
}

function statusToGrade(status: string): "A" | "B" | "C" | "D" | "F" {
  if (status === "good") return "A";
  if (status === "needs_attention") return "C";
  if (status === "critical") return "F";
  return "C";
}

function weightToImpact(weight: number): "high" | "medium" | "low" {
  if (weight >= 0.3) return "high";
  if (weight >= 0.15) return "medium";
  return "low";
}

const displayNames: Record<string, string> = {
  payment_history: "Payment History",
  credit_utilization: "Credit Usage",
  credit_age: "Credit Age",
  credit_mix: "Account Mix",
  inquiries: "Credit Inquiries",
};

const displayOrder = [
  "payment_history",
  "credit_utilization",
  "credit_age",
  "credit_mix",
  "inquiries",
];

export function CreditFactorsSection({
  factors,
  isLoading,
}: CreditFactorsSectionProps) {
  if (isLoading) {
    return (
      <div>
        <div className="animate-pulse h-7 w-40 bg-gray-200 rounded mt-6 mb-3.5" />
        <div className="bg-white rounded-[18px] shadow-sm border border-black/[0.04] p-1 px-5">
          {[0, 1, 2, 3, 4].map((i) => (
            <div key={i} className="animate-pulse h-12 bg-gray-100 rounded my-1" />
          ))}
        </div>
      </div>
    );
  }

  if (factors.length === 0) {
    return (
      <div>
        <h2 className="font-display font-[800] text-[24px] mt-6 mb-3.5">
          Credit Factors
        </h2>
        <p className="text-sm text-[#888]">
          Complete your credit profile to see factors
        </p>
      </div>
    );
  }

  const sorted = displayOrder
    .map((key) => factors.find((f) => f.factor_name === key))
    .filter(Boolean) as FactorAssessmentResponse[];

  return (
    <div>
      <h2 className="font-display font-[800] text-[24px] mt-6 mb-3.5">
        Credit Factors
      </h2>
      <p className="text-sm text-[#666] -mt-1.5 mb-4 leading-[1.45]">
        Key factors impacting your credit score
      </p>
      <div className="bg-white rounded-[18px] shadow-sm border border-black/[0.04] p-1 px-5">
        {sorted.map((factor, idx) => (
          <div key={factor.factor_name} className={idx === sorted.length - 1 ? "[&>div]:border-b-0" : ""}>
            <CreditFactorRow
              name={displayNames[factor.factor_name] ?? factor.factor_name}
              impact={weightToImpact(factor.weight)}
              grade={statusToGrade(factor.status)}
            />
          </div>
        ))}
      </div>
    </div>
  );
}
