"use client";

import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { VortexCard } from "@/components/ui/vortex-card";

interface ActionCardsProps {
  topStepDescription: string | null;
  pathProgress: { completed: number; total: number } | null;
  worstFactor: string | null;
  criticalFactorCount: number;
  isLoading: boolean;
}

function snakeToTitle(s: string): string {
  return s
    .split("_")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

export function ActionCards({
  topStepDescription,
  pathProgress,
  worstFactor,
  criticalFactorCount,
  isLoading,
}: ActionCardsProps) {
  const router = useRouter();

  if (isLoading) {
    return (
      <div className="space-y-4">
        <div className="animate-pulse rounded-[22px] bg-gray-200 min-h-[170px]" />
        <div className="animate-pulse rounded-[22px] bg-gray-200 min-h-[170px]" />
      </div>
    );
  }

  const hasProgress = pathProgress && pathProgress.total > 0;
  const progressPct = hasProgress
    ? Math.round((pathProgress.completed / pathProgress.total) * 100)
    : 0;

  const chevron = <span className="text-white/60 text-lg">&#x203A;</span>;

  return (
    <div className="space-y-4">
      {/* Card A — Score Boost */}
      <VortexCard variant="blue" onClick={() => router.push("/credit-builder/paths")}>
        <div className="p-5">
          <div className="text-[10px] font-bold uppercase tracking-[1.5px] text-white/70">
            POTENTIAL SCORE BOOST
          </div>
          <div className="text-[15px] font-semibold text-white mt-2 max-w-[85%]">
            {topStepDescription ?? "Start a credit improvement path to boost your score."}
          </div>
          {hasProgress ? (
            <div className="flex items-center gap-3 mt-3">
              <div className="flex-1 h-[5px] rounded-full bg-white/20 overflow-hidden">
                <div
                  className="h-full rounded-full bg-white transition-[width] duration-500"
                  style={{ width: `${progressPct}%` }}
                />
              </div>
              <span className="text-[12px] font-medium text-white/80">
                {pathProgress.completed}/{pathProgress.total} actions
              </span>
              {chevron}
            </div>
          ) : (
            <div className="mt-3 flex justify-end">{chevron}</div>
          )}
        </div>
      </VortexCard>

      {/* Card B — Risk Reduction */}
      <VortexCard variant="amber" onClick={() => router.push("/credit-builder/diagnostic")}>
        <div className="p-5">
          <div className="text-[10px] font-bold uppercase tracking-[1.5px] text-white/70">
            RISK REDUCTION
          </div>
          <div className="text-[15px] font-semibold text-white mt-2 max-w-[85%]">
            {worstFactor
              ? `Your ${snakeToTitle(worstFactor)} needs attention${criticalFactorCount > 1 ? ` (+${criticalFactorCount - 1} more)` : ""}`
              : "Review your credit factors to reduce risk"}
          </div>
          <div className="mt-3 flex justify-end">{chevron}</div>
        </div>
      </VortexCard>

      {/* Card C — Identity Protection */}
      <VortexCard variant="purple" onClick={() => toast("Coming in Scorecard Premium")}>
        <div className="p-5">
          <div className="text-[10px] font-bold uppercase tracking-[1.5px] text-white/70">
            IDENTITY PROTECTION
          </div>
          <div className="text-[15px] font-semibold text-white mt-2 max-w-[85%]">
            Your personal data was found in 0 known breaches
          </div>
          <div className="mt-3 flex justify-end">{chevron}</div>
        </div>
      </VortexCard>

      {/* Card D — Upcoming Payment */}
      <VortexCard variant="navy" onClick={() => toast("Payment reminders coming soon")}>
        <div className="p-5">
          <div className="text-[10px] font-bold uppercase tracking-[1.5px] text-white/70">
            UPCOMING PAYMENT
          </div>
          <div className="text-[15px] font-semibold text-white mt-2 max-w-[85%]">
            Set up payment reminders to never miss a due date
          </div>
          <div className="mt-3 flex justify-end">{chevron}</div>
        </div>
      </VortexCard>
    </div>
  );
}
