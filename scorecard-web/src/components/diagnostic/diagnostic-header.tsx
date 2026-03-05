"use client";

import { formatDate } from "@/lib/format";
import { SimulationDisclaimer } from "@/components/credit-builder/simulation-disclaimer";

interface DiagnosticHeaderProps {
  currentScore: number;
  scorePotential: number;
  generatedAt: string;
  expiresAt: string | null;
  onRefresh: () => void;
  isRefreshing: boolean;
  isMockData: boolean;
}

export function DiagnosticHeader({
  currentScore,
  scorePotential,
  generatedAt,
  expiresAt,
  onRefresh,
  isRefreshing,
  isMockData,
}: DiagnosticHeaderProps) {
  const min = 300;
  const max = 850;
  const currentPct = Math.min(100, Math.max(0, ((currentScore - min) / (max - min)) * 100));
  const potentialPct = Math.min(100, Math.max(0, ((currentScore + scorePotential - min) / (max - min)) * 100));

  return (
    <div className="rounded-card bg-white p-6 shadow-lg">
      {isMockData && (
        <div className="mb-4">
          <SimulationDisclaimer text="You're viewing sample data. Connect your accounts to see your personalized diagnostic report." />
        </div>
      )}

      <div className="flex items-end justify-between">
        <div>
          <p className="text-xs text-gray-400">Current Score</p>
          <span className="font-display text-3xl font-bold text-navy">
            {currentScore}
          </span>
        </div>
        <div className="text-right">
          <p className="text-xs text-gray-400">Potential</p>
          <span className="font-display text-3xl font-bold text-electric-blue">
            +{scorePotential}
          </span>
          <span className="ml-1 text-sm text-gray-400">pts</span>
        </div>
      </div>

      {/* Progress bar */}
      <div className="relative mt-3 h-2 w-full overflow-hidden rounded-full bg-gray-200">
        <div
          className="absolute h-full rounded-full bg-gradient-to-r from-electric-blue to-electric-blue-light transition-all duration-500"
          style={{ width: `${currentPct}%` }}
        />
        <div
          className="absolute h-full rounded-full bg-electric-blue/20 transition-all duration-500"
          style={{ left: `${currentPct}%`, width: `${potentialPct - currentPct}%` }}
        />
      </div>
      <div className="mt-1 flex justify-between text-[10px] text-gray-400">
        <span>{min}</span>
        <span>{max}</span>
      </div>

      <div className="mt-3 flex items-center justify-between">
        <p className="text-xs text-gray-400">
          Updated {formatDate(generatedAt)}
          {expiresAt && ` · Expires ${formatDate(expiresAt)}`}
        </p>
        <button
          onClick={onRefresh}
          disabled={isRefreshing}
          className="text-sm font-medium text-electric-blue hover:text-electric-blue-light disabled:opacity-50"
        >
          {isRefreshing ? "Refreshing…" : "Refresh"}
        </button>
      </div>
    </div>
  );
}
