interface UtilizationMeterProps {
  used: number;
  limit: number;
  showLabel?: boolean;
}

function getGradient(pct: number): string {
  if (pct <= 30) return "bg-gradient-to-r from-[#22AA44] to-[#88CC44]";
  if (pct <= 50) return "bg-gradient-to-r from-[#DDAA00] to-[#FFB870]";
  return "bg-gradient-to-r from-[#DD4444] to-[#FF6666]";
}

function getLabelColor(pct: number): string {
  if (pct <= 30) return "text-[#22AA44]";
  if (pct <= 50) return "text-[#DDAA00]";
  return "text-[#DD4444]";
}

export function UtilizationMeter({
  used,
  limit,
  showLabel,
}: UtilizationMeterProps) {
  const pct = limit > 0 ? (used / limit) * 100 : 0;
  const clampedPct = Math.min(pct, 100);
  const rounded = Math.round(pct);

  return (
    <div>
      <div className="w-full h-2.5 rounded-[5px] bg-[#f0f0f0] overflow-hidden">
        <div
          className={`h-full rounded-[5px] transition-[width] duration-[600ms] ease ${getGradient(pct)}`}
          style={{ width: `${clampedPct}%` }}
          role="meter"
          aria-valuenow={rounded}
          aria-valuemin={0}
          aria-valuemax={100}
          aria-label={`${rounded}% utilization`}
        />
      </div>
      {showLabel && (
        <div className={`text-xs font-semibold text-right mt-1 ${getLabelColor(pct)}`}>
          {rounded}%
        </div>
      )}
    </div>
  );
}
