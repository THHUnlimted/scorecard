"use client";

import { useRouter } from "next/navigation";
import { VortexCard } from "@/components/ui/vortex-card";

const opportunities = [
  { label: "POTENTIAL SAVING OPPORTUNITY", description: "Thinking about a new car? Check out your loan rates", href: "/auto" },
  { label: "POTENTIAL GRADE INCREASE", description: "Learn how you can improve your score factor grades.", href: "/credit-builder/diagnostic" },
] as const;

export function OpportunityCards() {
  const router = useRouter();

  return (
    <div className="space-y-4">
      {opportunities.map((opp) => (
        <VortexCard key={opp.label} variant="blue" onClick={() => router.push(opp.href)}>
          <div className="p-5">
            <div className="text-[10px] font-bold uppercase tracking-[1.5px] text-white/70">
              {opp.label}
            </div>
            <div className="text-[15px] font-semibold text-white mt-2">
              {opp.description}
            </div>
            <div className="mt-2 flex justify-end">
              <span className="text-white/60 text-lg">&#x203A;</span>
            </div>
          </div>
        </VortexCard>
      ))}
    </div>
  );
}
