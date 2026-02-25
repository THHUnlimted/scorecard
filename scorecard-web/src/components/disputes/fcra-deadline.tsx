"use client";

interface FcraDeadlineProps {
  responseDueAt: string | null;
}

/**
 * Displays the FCRA 30-day response deadline countdown.
 * Shows days remaining with color-coded urgency.
 */
export function FcraDeadline({ responseDueAt }: FcraDeadlineProps) {
  if (!responseDueAt) return null;

  const dueDate = new Date(responseDueAt);
  const now = new Date();
  const diffMs = dueDate.getTime() - now.getTime();
  const daysRemaining = Math.ceil(diffMs / (1000 * 60 * 60 * 24));

  let colorClass: string;
  let urgency: string;
  if (daysRemaining <= 0) {
    colorClass = "bg-red-100 text-red-700 border-red-200";
    urgency = "Overdue";
  } else if (daysRemaining <= 7) {
    colorClass = "bg-red-50 text-red-600 border-red-200";
    urgency = `${daysRemaining} day${daysRemaining === 1 ? "" : "s"} remaining`;
  } else if (daysRemaining <= 15) {
    colorClass = "bg-amber-50 text-amber-700 border-amber-200";
    urgency = `${daysRemaining} days remaining`;
  } else {
    colorClass = "bg-blue-50 text-blue-700 border-blue-200";
    urgency = `${daysRemaining} days remaining`;
  }

  return (
    <div className={`rounded-lg border p-3 ${colorClass}`}>
      <div className="flex items-center justify-between">
        <div>
          <p className="text-xs font-medium uppercase opacity-70">
            FCRA Response Deadline
          </p>
          <p className="text-sm font-semibold">{urgency}</p>
        </div>
        <time className="text-xs opacity-70" dateTime={responseDueAt}>
          Due{" "}
          {dueDate.toLocaleDateString("en-US", {
            month: "short",
            day: "numeric",
            year: "numeric",
          })}
        </time>
      </div>
    </div>
  );
}
