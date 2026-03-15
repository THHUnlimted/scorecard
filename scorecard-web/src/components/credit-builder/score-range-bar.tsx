"use client";

import type { ScoreRange } from "@/lib/api-client";
import { formatScoringModel } from "@/lib/format";

interface ScoreRangeBarProps {
  range: ScoreRange;
}

export function ScoreRangeBar({ range }: ScoreRangeBarProps) {
  const isPositive = range.change_high > 0;
  const isNegative = range.change_low < 0 && range.change_high < 0;
  const changeColor = isPositive
    ? "text-green-600"
    : isNegative
      ? "text-red-600"
      : "text-gray-500";

  // Normalize to 300-850 range for visual bar
  const min = 300;
  const max = 850;
  const clamp = (v: number) => Math.max(min, Math.min(max, v));
  const currentPct = ((clamp(range.current_score) - min) / (max - min)) * 100;
  const lowPct = ((clamp(range.estimated_low) - min) / (max - min)) * 100;
  const highPct = ((clamp(range.estimated_high) - min) / (max - min)) * 100;

  return (
    <div className="rounded-lg bg-white p-3 shadow-sm" aria-label={`${formatScoringModel(range.scoring_model)} score range`}>
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-navy">
          {formatScoringModel(range.scoring_model)}
        </span>
        <span className={`text-xs font-semibold ${changeColor}`}>
          {range.change_low >= 0 ? "+" : ""}
          {range.change_low} to {range.change_high >= 0 ? "+" : ""}
          {range.change_high}
        </span>
      </div>
      <div className="relative mt-2 h-2 w-full rounded-full bg-gray-100">
        {/* Current score marker */}
        <div
          className="absolute top-0 h-2 w-0.5 rounded-full bg-navy"
          style={{ left: `${currentPct}%` }}
          aria-hidden="true"
        />
        {/* Estimated range */}
        <div
          className={`absolute top-0 h-2 rounded-full ${
            isPositive
              ? "bg-green-300"
              : isNegative
                ? "bg-red-300"
                : "bg-gray-300"
          } opacity-60`}
          style={{
            left: `${Math.min(lowPct, highPct)}%`,
            width: `${Math.abs(highPct - lowPct)}%`,
          }}
          aria-hidden="true"
        />
      </div>
      <div className="mt-1 flex items-center justify-between text-[10px] text-gray-400">
        <span>Current: {range.current_score}</span>
        <span>
          Est: {range.estimated_low}–{range.estimated_high}
        </span>
      </div>
    </div>
  );
}
