"use client";

import Link from "next/link";

interface NextActionCardProps {
  action: string;
  hasActivePath: boolean;
  primaryDragFactor: string;
}

export function NextActionCard({
  action,
  hasActivePath,
  primaryDragFactor,
}: NextActionCardProps) {
  if (!action) return null;

  return (
    <div className="rounded-card border-2 border-amber-gold bg-white p-5 shadow-lg">
      <span className="inline-block rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-semibold text-amber-800">
        Next Step
      </span>

      <p className="mt-2 text-sm font-semibold text-navy">{action}</p>

      <p className="mt-1 text-xs text-gray-400">
        Primary factor: {primaryDragFactor.split("_").join(" ")}
      </p>

      <div className="mt-3 flex items-center gap-3">
        <Link
          href="/credit-builder/simulate"
          className="rounded-lg bg-electric-blue px-4 py-2 text-xs font-semibold text-white hover:bg-electric-blue-light transition-colors"
        >
          Simulate Impact
        </Link>
        {hasActivePath && (
          <Link
            href="/credit-builder/paths"
            className="rounded-lg border border-electric-blue px-4 py-2 text-xs font-semibold text-electric-blue hover:bg-electric-blue/5 transition-colors"
          >
            Go to Step
          </Link>
        )}
      </div>
    </div>
  );
}
