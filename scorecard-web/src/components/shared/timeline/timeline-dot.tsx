"use client";

import type { DotVariant } from "./types";

interface TimelineDotProps {
  variant: DotVariant;
  colorClass: string;
  /** Whether to show the pulsing live indicator */
  pulsing?: boolean;
}

/**
 * Progress dot from DESIGN_SYSTEM.md: filled/progress/empty dot system.
 * - filled: solid circle (completed states)
 * - progress: ring with inner dot + optional pulse (active states)
 * - empty: empty ring (inactive states)
 */
export function TimelineDot({ variant, colorClass, pulsing }: TimelineDotProps) {
  if (variant === "filled") {
    return (
      <div
        className={`h-3.5 w-3.5 rounded-full ${colorClass} shrink-0`}
        role="listitem"
        aria-hidden="true"
      />
    );
  }

  if (variant === "progress") {
    return (
      <div className="relative h-3.5 w-3.5 shrink-0" role="listitem" aria-hidden="true">
        <div
          className={`absolute inset-0 rounded-full border-2 ${colorClass.replace("bg-", "border-")}`}
        />
        <div
          className={`absolute inset-[3px] rounded-full ${colorClass} ${pulsing ? "animate-pulse-live" : ""}`}
        />
      </div>
    );
  }

  // empty
  return (
    <div
      className="h-3.5 w-3.5 rounded-full border-2 border-gray-300 shrink-0"
      role="listitem"
      aria-hidden="true"
    />
  );
}
