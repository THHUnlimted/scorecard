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

function scoreRatio(score: number): number {
  return Math.max(0, Math.min(1, (score - 300) / 550));
}

function scoreColor(score: number): string {
  if (score >= 740) return "#22C55E";
  if (score >= 670) return "#3B82F6";
  if (score >= 580) return "#F59E0B";
  return "#EF4444";
}

function scoreLabel(score: number): string {
  if (score >= 740) return "Excellent";
  if (score >= 670) return "Good";
  if (score >= 580) return "Fair";
  return "Poor";
}

function ScoreArc({ score }: { score: number }) {
  const ratio = scoreRatio(score);
  const color = scoreColor(score);
  const cx = 100, cy = 100, r = 82;
  const startAngle = 150, sweepAngle = 240;
  const endAngle = startAngle + sweepAngle;

  function polarToCart(angleDeg: number) {
    const rad = (angleDeg * Math.PI) / 180;
    return { x: cx + r * Math.cos(rad), y: cy + r * Math.sin(rad) };
  }

  const bgStart = polarToCart(startAngle);
  const bgEnd = polarToCart(endAngle);
  const bgPath = `M ${bgStart.x} ${bgStart.y} A ${r} ${r} 0 1 1 ${bgEnd.x} ${bgEnd.y}`;
  const fillEnd = polarToCart(startAngle + sweepAngle * ratio);
  const largeArc = sweepAngle * ratio > 180 ? 1 : 0;
  const fillPath = `M ${bgStart.x} ${bgStart.y} A ${r} ${r} 0 ${largeArc} 1 ${fillEnd.x} ${fillEnd.y}`;

  return (
    <svg viewBox="0 0 200 170" className="w-[200px] h-[170px] mx-auto">
      <defs>
        <linearGradient id="scoreGrad" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stopColor={color} stopOpacity="0.5" />
          <stop offset="100%" stopColor={color} />
        </linearGradient>
      </defs>
      <path d={bgPath} fill="none" stroke="#E5E7EB" strokeWidth="10" strokeLinecap="round" />
      {ratio > 0 && (
        <path d={fillPath} fill="none" stroke="url(#scoreGrad)" strokeWidth="10" strokeLinecap="round" />
      )}
      {ratio > 0 && (
        <circle cx={fillEnd.x} cy={fillEnd.y} r="6" fill={color} opacity="0.25" />
      )}
    </svg>
  );
}

export function BureauScoreStrip({ scores, className, onAddScore }: BureauScoreStripProps) {
  const defaultIndex = scores.findIndex((s) => s.score !== null);
  const [activeIndex, setActiveIndex] = useState(
    defaultIndex >= 0 ? defaultIndex : 0
  );

  const active = scores[activeIndex];

  return (
    <div className={className}>
      {/* Pill tab bar */}
      <div role="tablist" className="flex gap-1 p-1 bg-[#f0f0f0] rounded-full">
        {scores.map((s, i) => (
          <button
            key={s.bureau}
            role="tab"
            aria-selected={i === activeIndex}
            aria-controls={`panel-${s.bureau}`}
            onClick={() => setActiveIndex(i)}
            className={`flex-1 text-center py-2 text-[13px] font-semibold tracking-[0.2px] font-body rounded-full transition-all duration-200 ${
              i === activeIndex
                ? "bg-white text-black shadow-sm"
                : "text-[#999] hover:text-[#666]"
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
          className="pt-2 pb-2 text-center"
        >
          {active.score !== null ? (
            <div className="relative">
              <ScoreArc score={active.score} />
              <div className="absolute inset-0 flex flex-col items-center justify-center" style={{ top: '16px' }}>
                <div className="font-display font-[900] text-[64px] leading-none tracking-[-3px] text-black">
                  {active.score}
                </div>
                <div
                  className="text-[11px] font-bold uppercase tracking-[1px] mt-1.5 px-2.5 py-0.5 rounded-full"
                  style={{
                    color: scoreColor(active.score),
                    backgroundColor: scoreColor(active.score) + "15",
                  }}
                >
                  {scoreLabel(active.score)}
                </div>
              </div>
              <div className="-mt-3">
                <div className="text-[12px] font-semibold text-[#888] tracking-[0.3px]">
                  {active.model}
                </div>
                <div className="text-[11px] text-[#bbb] mt-0.5">
                  {active.updatedLabel}
                </div>
              </div>
            </div>
          ) : (
            <button
              type="button"
              onClick={() => onAddScore?.(active.bureau)}
              className="group flex flex-col items-center gap-1 mx-auto py-8"
              aria-label={`Add ${bureauDisplayName[active.bureau] ?? active.bureau} score`}
              data-testid={`add-score-${active.bureau}`}
            >
              <div className="w-16 h-16 rounded-full border-2 border-dashed border-[#ccc] flex items-center justify-center transition-colors duration-200 group-hover:border-blue-400">
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" className="text-[#ccc] group-hover:text-blue-400 transition-colors duration-200">
                  <path d="M12 5v14M5 12h14" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
                </svg>
              </div>
              <span className="text-[12px] font-semibold tracking-[0.3px] text-[#aaa] transition-colors duration-200 group-hover:text-blue-500 mt-1">
                Add Score
              </span>
            </button>
          )}
        </div>
      )}
    </div>
  );
}
