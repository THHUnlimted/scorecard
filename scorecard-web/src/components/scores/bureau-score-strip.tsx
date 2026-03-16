"use client";

import { useState } from "react";

export interface BureauScore {
  bureau: "transunion" | "equifax" | "experian";
  score: number | null;
  model: string;
  updatedLabel: string;
}

interface BureauScoreStripProps {
  scores: BureauScore[];
  className?: string;
  onAddScore?: (bureau: "transunion" | "equifax" | "experian") => void;
}

const bureauDisplayName: Record<string, string> = {
  transunion: "TransUnion",
  equifax: "Equifax",
  experian: "Experian",
};

export function BureauScoreStrip({ scores, className, onAddScore }: BureauScoreStripProps) {
  const defaultIndex = scores.findIndex((s) => s.score !== null);
  const [activeIndex, setActiveIndex] = useState(
    defaultIndex >= 0 ? defaultIndex : 0
  );

  const active = scores[activeIndex];

  return (
    <div className={className}>
      {/* Tab bar */}
      <div
        role="tablist"
        className="flex border-b border-[#eee]"
      >
        {scores.map((s, i) => (
          <button
            key={s.bureau}
            role="tab"
            aria-selected={i === activeIndex}
            aria-controls={`panel-${s.bureau}`}
            onClick={() => setActiveIndex(i)}
            className={`flex-1 text-center pb-2.5 pt-1 text-[13px] font-medium tracking-[0.2px] font-body border-b-[2.5px] transition-all duration-[250ms] ease ${
              i === activeIndex
                ? "text-black border-black"
                : "text-[#bbb] border-transparent"
            }`}
          >
            {bureauDisplayName[s.bureau] ?? s.bureau}
          </button>
        ))}
      </div>

      {/* Score panel */}
      {active && (
        <div
          role="tabpanel"
          id={`panel-${active.bureau}`}
          className="pt-5 pb-2 text-center"
        >
          {active.score !== null ? (
            <>
              <div className="font-display font-[900] text-[72px] leading-none tracking-[-3px] text-black">
                {active.score}
              </div>
              <div className="text-xs font-semibold text-[#999] tracking-[0.5px] mt-1.5">
                {active.model}
              </div>
              <div className="mt-1">
                <span className="text-[11px] text-[#aaa]">
                  {active.updatedLabel}
                </span>
                <span className="text-xs font-semibold text-electric-blue ml-1.5">
                  {bureauDisplayName[active.bureau] ?? active.bureau}
                </span>
              </div>
            </>
          ) : (
            <button
              type="button"
              onClick={() => onAddScore?.(active.bureau)}
              className="group flex flex-col items-center gap-1 mx-auto"
              aria-label={`Add ${bureauDisplayName[active.bureau] ?? active.bureau} score`}
              data-testid={`add-score-${active.bureau}`}
            >
              <div className="font-display font-[900] text-[72px] leading-none tracking-[-3px] text-[#ccc] transition-colors duration-200 group-hover:text-electric-blue group-active:text-electric-blue">
                +
              </div>
              <span className="text-[11px] font-semibold tracking-[0.5px] text-[#aaa] transition-colors duration-200 group-hover:text-electric-blue group-active:text-electric-blue">
                Add Score
              </span>
            </button>
          )}
        </div>
      )}
    </div>
  );
}
