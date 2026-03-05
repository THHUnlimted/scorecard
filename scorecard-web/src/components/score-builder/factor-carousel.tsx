"use client";

import { useRef, useState, useCallback, useEffect } from "react";
import type { ApprovalFactor } from "@/lib/score-builder-data.mock";
import { FactorCard } from "./factor-card";
import { TipCard } from "./tip-card";

interface FactorCarouselProps {
  factors: ApprovalFactor[];
  tip: string;
  /** Map of factor name → user's current value for gauge positioning */
  userValues: Record<string, number>;
}

export function FactorCarousel({ factors, tip, userValues }: FactorCarouselProps) {
  const scrollRef = useRef<HTMLDivElement>(null);
  const totalItems = factors.length + 1; // factors + tip card
  const [activeIndex, setActiveIndex] = useState(0);

  const handleScroll = useCallback(() => {
    const el = scrollRef.current;
    if (!el) return;
    // Each card is ~256px (w-64) + gap
    const cardWidth = 264;
    const index = Math.round(el.scrollLeft / cardWidth);
    setActiveIndex(Math.min(index, totalItems - 1));
  }, [totalItems]);

  useEffect(() => {
    const el = scrollRef.current;
    if (!el) return;
    el.addEventListener("scroll", handleScroll, { passive: true });
    return () => el.removeEventListener("scroll", handleScroll);
  }, [handleScroll]);

  function scrollToIndex(index: number) {
    const el = scrollRef.current;
    if (!el) return;
    el.scrollTo({ left: index * 264, behavior: "smooth" });
  }

  return (
    <div>
      <div
        ref={scrollRef}
        className="flex gap-3 overflow-x-auto scroll-smooth snap-x snap-mandatory pb-3 scrollbar-hide"
        role="region"
        aria-label="Factor carousel"
      >
        {factors.map((factor) => (
          <FactorCard
            key={factor.name}
            factor={factor}
            userValue={userValues[factor.name] ?? 0}
          />
        ))}
        <TipCard text={tip} />
      </div>

      {/* Dot navigation */}
      <div className="mt-2 flex items-center justify-center gap-1.5" role="tablist" aria-label="Carousel navigation">
        {Array.from({ length: totalItems }, (_, i) => (
          <button
            key={i}
            onClick={() => scrollToIndex(i)}
            className={`rounded-full transition-all ${
              i === activeIndex
                ? "h-2 w-[22px] bg-electric-blue"
                : "h-2 w-2 bg-gray-300"
            }`}
            role="tab"
            aria-selected={i === activeIndex}
            aria-label={`Go to ${i < factors.length ? factors[i].name : "Tip"}`}
          />
        ))}
      </div>
    </div>
  );
}
