"use client";

interface PercentileBarProps {
  /** Percentile value 0-100 */
  percentile: number;
  /** Descriptive text */
  text: string;
}

/**
 * 10-block percentile indicator. Active blocks are filled to
 * show which decile the user falls into.
 */
export function PercentileBar({ percentile, text }: PercentileBarProps) {
  const activeBlocks = Math.max(0, Math.min(10, Math.round(percentile / 10)));

  return (
    <div aria-label={`Percentile: ${percentile}%`}>
      <div className="flex gap-1">
        {Array.from({ length: 10 }, (_, i) => (
          <div
            key={i}
            className={`h-2 flex-1 rounded-sm ${
              i < activeBlocks ? "bg-electric-blue" : "bg-gray-200"
            }`}
            aria-hidden="true"
          />
        ))}
      </div>
      <p className="mt-1 text-[10px] text-gray-500">{text}</p>
    </div>
  );
}
