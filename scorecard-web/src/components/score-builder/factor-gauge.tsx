"use client";

interface FactorGaugeProps {
  /** User's current value */
  value: number;
  /** Min of the full gauge range */
  gaugeMin: number;
  /** Max of the full gauge range */
  gaugeMax: number;
  /** Start of the approval zone */
  approvalZoneMin: number;
  /** End of the approval zone */
  approvalZoneMax: number;
}

/**
 * Horizontal gauge with red→yellow→green gradient, pin indicator,
 * and dashed approval zone overlay.
 */
export function FactorGauge({
  value,
  gaugeMin,
  gaugeMax,
  approvalZoneMin,
  approvalZoneMax,
}: FactorGaugeProps) {
  const range = gaugeMax - gaugeMin;
  if (range <= 0) return null;

  const clamp = (v: number) => Math.max(0, Math.min(100, ((v - gaugeMin) / range) * 100));
  const pinPct = clamp(value);
  const zoneStartPct = clamp(approvalZoneMin);
  const zoneEndPct = clamp(approvalZoneMax);

  return (
    <div className="relative h-3 w-full" role="img" aria-label={`Gauge showing value at ${Math.round(pinPct)}%`}>
      {/* Track with gradient: red→yellow→green */}
      <div
        className="absolute inset-0 rounded-full"
        style={{
          background: "linear-gradient(to right, #ef4444, #f59e0b, #22c55e)",
        }}
      />

      {/* Approval zone overlay (dashed border) */}
      <div
        className="absolute top-0 h-full rounded-sm border-2 border-dashed border-white/70"
        style={{
          left: `${zoneStartPct}%`,
          width: `${zoneEndPct - zoneStartPct}%`,
        }}
        aria-hidden="true"
      />

      {/* Pin indicator */}
      <div
        className="absolute -top-0.5 h-4 w-1 rounded-full bg-navy shadow-md"
        style={{ left: `calc(${pinPct}% - 2px)` }}
        aria-hidden="true"
      />
    </div>
  );
}
