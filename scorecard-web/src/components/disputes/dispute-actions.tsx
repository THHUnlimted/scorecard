"use client";

import { useUser } from "@clerk/nextjs";
import { useTransitionMutation } from "@/hooks/use-disputes";
import { getTriggerLabel } from "@/lib/dispute-states";
import { ApiError } from "@/lib/api-client";

interface DisputeActionsProps {
  instanceId: string;
  allowedTriggers: string[];
}

/**
 * Renders action buttons for available state transitions.
 * Uses the authenticated user's ID as the actor for each transition.
 */
export function DisputeActions({ instanceId, allowedTriggers }: DisputeActionsProps) {
  const { user } = useUser();
  const transition = useTransitionMutation(instanceId);

  if (allowedTriggers.length === 0) return null;

  function handleTransition(trigger: string) {
    if (!user?.id) return;
    transition.mutate({
      trigger,
      actor_type: "user",
      actor_id: user.id,
      correlation_id: crypto.randomUUID(),
    });
  }

  // Separate primary (positive) actions from secondary (negative) actions
  const negativeActions = ["dismiss", "abandon", "resolve_denied"];

  return (
    <div className="rounded-card bg-white p-6 shadow-lg">
      <h3 className="mb-4 font-display text-lg font-bold text-navy">
        Available Actions
      </h3>

      {transition.error && (
        <div className="mb-4 rounded-lg bg-red-50 p-3 text-sm text-red-700" role="alert">
          <p className="font-medium">Transition failed</p>
          <p className="mt-1">
            {transition.error instanceof ApiError
              ? transition.error.message
              : "An unexpected error occurred"}
          </p>
        </div>
      )}

      <div className="flex flex-wrap gap-2">
        {allowedTriggers.map((trigger) => {
          const isNegative = negativeActions.includes(trigger);
          return (
            <button
              key={trigger}
              onClick={() => handleTransition(trigger)}
              disabled={transition.isPending}
              className={`rounded-lg px-4 py-2 text-sm font-medium transition-colors disabled:opacity-50 ${
                isNegative
                  ? "border border-gray-300 text-gray-700 hover:bg-gray-50"
                  : "bg-electric-blue text-white hover:bg-electric-blue-light"
              }`}
              aria-label={getTriggerLabel(trigger)}
            >
              {transition.isPending ? "..." : getTriggerLabel(trigger)}
            </button>
          );
        })}
      </div>
    </div>
  );
}
