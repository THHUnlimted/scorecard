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
    return <div className="animate-pulse rounded-[20px] min-h-[130px] bg-gray-200" />;
  }

  return (
    <VortexCard
      variant="blue"
      className="min-h-[130px] mb-5"
      onClick={() => router.push("/credit-builder/diagnostic")}
    >
      <div className="flex items-center justify-between gap-4">
        <div className="flex-1">
          <div className="text-[11px] font-semibold uppercase tracking-[1.5px] text-blue-400 mb-2">
            Credit Diagnostic
          </div>
          {currentScore !== null && scorePotential !== null ? (
            <>
              <p className="text-white font-semibold text-[16px] max-w-[90%] leading-snug">
                See what&apos;s dragging your score down and get a personalized plan to fix it.
              </p>
              <div className="flex items-center gap-2.5 mt-3">
                <span className="font-display font-[900] text-[26px] text-white">
                  {currentScore}
                </span>
                <svg width="16" height="12" viewBox="0 0 16 12" fill="none" className="opacity-40">
                  <path d="M1 6h12M10 2l4 4-4 4" stroke="white" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
                <span className="font-display font-[900] text-[26px] text-blue-400">
                  {scorePotential}
                </span>
              </div>
            </>
          ) : (
            <p className="text-white font-semibold text-[16px] leading-snug">
              Run your first diagnostic
            </p>
          )}
        </div>
        <div className="w-8 h-8 rounded-full bg-white/10 flex items-center justify-center flex-shrink-0">
          <svg width="11" height="11" viewBox="0 0 10 10" fill="none">
            <path d="M3.5 2L6.5 5L3.5 8" stroke="rgba(255,255,255,0.7)" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </div>
      </div>
    </VortexCard>
  );
}
