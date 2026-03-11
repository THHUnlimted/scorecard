"use client";

import { useRouter } from "next/navigation";
import { VortexCard } from "@/components/ui/vortex-card";

interface DiagnosticVortexProps {
  currentScore: number | null;
  scorePotential: number | null;
  isLoading: boolean;
}

export function DiagnosticVortex({
  currentScore,
  scorePotential,
  isLoading,
}: DiagnosticVortexProps) {
  const router = useRouter();

  if (isLoading) {
    return <div className="animate-pulse rounded-[18px] min-h-[130px] bg-gray-200" />;
  }

  return (
    <VortexCard
      variant="blue"
      className="min-h-[130px] mb-5"
      onClick={() => router.push("/credit-builder/diagnostic")}
    >
      <div className="flex items-center justify-between">
        <div className="flex-1">
          <div className="text-[10.5px] font-bold uppercase tracking-[1.8px] text-[#44DDDD] mb-1.5">
            Credit Diagnostic
          </div>
          {currentScore !== null && scorePotential !== null ? (
            <>
              <p className="text-white font-semibold text-[18px] max-w-[85%] leading-snug">
                See what&apos;s dragging your score down and get a personalized plan to fix it.
              </p>
              <div className="flex items-center gap-2 mt-2.5">
                <span className="font-display font-[900] text-[24px] text-white">
                  {currentScore}
                </span>
                <span className="text-white/50 text-sm">→</span>
                <span className="font-display font-[900] text-[24px] text-[#66AAFF]">
                  {scorePotential}
                </span>
              </div>
            </>
          ) : (
            <p className="text-white font-semibold text-[18px] max-w-[85%] leading-snug">
              Run your first diagnostic
            </p>
          )}
        </div>
        <div className="text-white/70 text-[22px] flex-shrink-0">›</div>
      </div>
    </VortexCard>
  );
}
