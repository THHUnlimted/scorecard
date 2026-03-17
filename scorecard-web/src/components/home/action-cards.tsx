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

const ACCENT = {
  blue: "text-blue-400",
  amber: "text-amber-400",
  purple: "text-violet-400",
  navy: "text-indigo-400",
} as const;

function CardChevron() {
  return (
    <div className="w-8 h-8 rounded-full bg-white/10 flex items-center justify-center flex-shrink-0">
      <svg width="11" height="11" viewBox="0 0 10 10" fill="none">
        <path
          d="M3.5 2L6.5 5L3.5 8"
          stroke="rgba(255,255,255,0.7)"
          strokeWidth="1.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    </div>
  );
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
        <div className="animate-pulse rounded-[20px] bg-gray-200 min-h-[140px]" />
        <div className="animate-pulse rounded-[20px] bg-gray-200 min-h-[140px]" />
      </div>
    );
  }

  const hasProgress = pathProgress && pathProgress.total > 0;
  const progressPct = hasProgress
    ? Math.round((pathProgress.completed / pathProgress.total) * 100)
    : 0;

  return (
    <div className="space-y-4">
      {/* Card A — Score Boost */}
      <VortexCard variant="blue" onClick={() => router.push("/credit-builder/paths")}>
        <div className="flex items-center justify-between gap-4">
          <div className="flex-1 min-w-0">
            <div className={`text-[11px] font-semibold uppercase tracking-[1.5px] ${ACCENT.blue} mb-2`}>
              Score Boost
            </div>
            <div className="text-[16px] font-semibold text-white leading-snug">
              {topStepDescription ?? "Start a credit improvement path to boost your score."}
            </div>
            {hasProgress && (
              <div className="flex items-center gap-3 mt-3">
                <div className="flex-1 h-[4px] rounded-full bg-white/15 overflow-hidden">
                  <div
                    className="h-full rounded-full bg-blue-400 transition-[width] duration-500"
                    style={{ width: `${progressPct}%` }}
                  />
                </div>
                <span className="text-[12px] font-medium text-white/60 whitespace-nowrap">
                  {pathProgress.completed}/{pathProgress.total}
                </span>
              </div>
            )}
          </div>
          <CardChevron />
        </div>
      </VortexCard>

      {/* Card B — Risk Reduction */}
      <VortexCard variant="amber" onClick={() => router.push("/credit-builder/diagnostic")}>
        <div className="flex items-center justify-between gap-4">
          <div className="flex-1 min-w-0">
            <div className={`text-[11px] font-semibold uppercase tracking-[1.5px] ${ACCENT.amber} mb-2`}>
              Risk Reduction
            </div>
            <div className="text-[16px] font-semibold text-white leading-snug">
              {worstFactor
                ? `Your ${snakeToTitle(worstFactor)} needs attention${criticalFactorCount > 1 ? ` (+${criticalFactorCount - 1} more)` : ""}`
                : "Review your credit factors to reduce risk"}
            </div>
          </div>
          <CardChevron />
        </div>
      </VortexCard>

      {/* Card C — Identity Protection */}
      <VortexCard variant="purple" onClick={() => toast("Coming in Scorecard Premium")}>
        <div className="flex items-center justify-between gap-4">
          <div className="flex-1 min-w-0">
            <div className={`text-[11px] font-semibold uppercase tracking-[1.5px] ${ACCENT.purple} mb-2`}>
              Identity Protection
            </div>
            <div className="text-[16px] font-semibold text-white leading-snug">
              Your personal data was found in 0 known breaches
            </div>
          </div>
          <CardChevron />
        </div>
      </VortexCard>

      {/* Card D — Upcoming Payment */}
      <VortexCard variant="navy" onClick={() => toast("Payment reminders coming soon")}>
        <div className="flex items-center justify-between gap-4">
          <div className="flex-1 min-w-0">
            <div className={`text-[11px] font-semibold uppercase tracking-[1.5px] ${ACCENT.navy} mb-2`}>
              Upcoming Payment
            </div>
            <div className="text-[16px] font-semibold text-white leading-snug">
              Set up payment reminders to never miss a due date
            </div>
          </div>
          <CardChevron />
        </div>
      </VortexCard>
    </div>
  );
}
