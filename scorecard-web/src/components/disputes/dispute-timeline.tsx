"use client";

import { useState } from "react";
import type { TransitionRecord } from "@/lib/api-client";
import { getStateDisplay } from "@/lib/dispute-states";
import { TimelineDot } from "@/components/ui/timeline-dot";

interface DisputeTimelineProps {
  transitions: TransitionRecord[];
  currentState: string;
}

/**
 * Credit Builder timeline component (DESIGN_SYSTEM.md):
 * Expandable cards with vertical timeline, pulsing live indicator,
 * step-by-step layout matching the HTML prototype pattern.
 *
 * Renders dispute transition history as a vertical timeline with
 * filled/progress/empty dots per the design system.
 */
export function DisputeTimeline({ transitions, currentState }: DisputeTimelineProps) {
  const [expandedIndex, setExpandedIndex] = useState<number | null>(null);
  const currentDisplay = getStateDisplay(currentState);

  return (
    <div className="rounded-card bg-white p-6 shadow-lg">
      <div className="mb-4 flex items-center justify-between">
        <h3 className="font-display text-lg font-bold text-navy">
          Dispute Timeline
        </h3>
        <div className="flex items-center gap-2">
          {!currentDisplay.terminal && (
            <span className="relative flex h-2.5 w-2.5">
              <span className="absolute inline-flex h-full w-full animate-pulse-live rounded-full bg-green-400 opacity-75" />
              <span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-green-500" />
            </span>
          )}
          <span className="text-xs font-medium text-gray-500">
            {currentDisplay.terminal ? "Completed" : "Active"}
          </span>
        </div>
      </div>

      {/* Current state banner */}
      <div className="mb-6 rounded-xl bg-scorecard-bg p-4">
        <div className="flex items-center gap-3">
          <TimelineDot
            variant={currentDisplay.dotVariant}
            colorClass={currentDisplay.dotColor}
            pulsing={!currentDisplay.terminal}
          />
          <div>
            <p className="text-sm font-semibold text-navy">
              {currentDisplay.label}
            </p>
            <p className="text-xs text-gray-500">{currentDisplay.description}</p>
          </div>
        </div>
      </div>

      {/* Timeline entries */}
      {transitions.length === 0 ? (
        <p className="text-center text-sm text-gray-400">
          No transitions recorded yet
        </p>
      ) : (
        <ol className="relative ml-1.5" aria-label="Dispute transition history">
          {transitions.map((transition, index) => {
            const isLast = index === transitions.length - 1;
            const toDisplay = getStateDisplay(transition.to_state);
            const isExpanded = expandedIndex === index;

            return (
              <li key={transition.id} className="relative pb-6 last:pb-0">
                {/* Vertical connector line */}
                {!isLast && (
                  <div className="absolute left-[6px] top-5 bottom-0 w-0.5 bg-gray-200" />
                )}

                <button
                  className="flex w-full items-start gap-3 text-left"
                  onClick={() =>
                    setExpandedIndex(isExpanded ? null : index)
                  }
                  aria-expanded={isExpanded}
                  aria-label={`Transition to ${toDisplay.label}`}
                >
                  <TimelineDot
                    variant={toDisplay.dotVariant}
                    colorClass={toDisplay.dotColor}
                    pulsing={isLast && !currentDisplay.terminal}
                  />
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center justify-between gap-2">
                      <p className="text-sm font-medium text-gray-900 truncate">
                        {toDisplay.label}
                      </p>
                      {transition.created_at && (
                        <time
                          className="shrink-0 text-xs text-gray-400"
                          dateTime={transition.created_at}
                        >
                          {formatDate(transition.created_at)}
                        </time>
                      )}
                    </div>

                    {/* Expanded details */}
                    {isExpanded && (
                      <div className="mt-2 rounded-lg bg-gray-50 p-3">
                        <dl className="space-y-1 text-xs">
                          <div className="flex gap-2">
                            <dt className="font-medium text-gray-500">From:</dt>
                            <dd className="text-gray-700">
                              {getStateDisplay(transition.from_state).label}
                            </dd>
                          </div>
                          <div className="flex gap-2">
                            <dt className="font-medium text-gray-500">Trigger:</dt>
                            <dd className="text-gray-700">
                              {transition.trigger.replace(/_/g, " ")}
                            </dd>
                          </div>
                          <div className="flex gap-2">
                            <dt className="font-medium text-gray-500">Actor:</dt>
                            <dd className="text-gray-700">
                              {transition.actor_type} ({transition.actor_id})
                            </dd>
                          </div>
                          {transition.metadata && Object.keys(transition.metadata).length > 0 && (
                            <div className="flex gap-2">
                              <dt className="font-medium text-gray-500">Details:</dt>
                              <dd className="text-gray-700">
                                {JSON.stringify(transition.metadata)}
                              </dd>
                            </div>
                          )}
                        </dl>
                      </div>
                    )}
                  </div>
                </button>
              </li>
            );
          })}
        </ol>
      )}
    </div>
  );
}

function formatDate(isoString: string): string {
  try {
    const date = new Date(isoString);
    return date.toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      year: "numeric",
      hour: "numeric",
      minute: "2-digit",
    });
  } catch {
    return isoString;
  }
}
