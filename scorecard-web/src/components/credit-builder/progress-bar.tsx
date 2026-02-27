"use client";

interface ProgressBarProps {
  total: number;
  completed: number;
  percentComplete: number;
}

export function ProgressBar({ total, completed, percentComplete }: ProgressBarProps) {
  const clamped = Math.min(100, Math.max(0, percentComplete));

  return (
    <div className="rounded-card bg-white p-4 shadow-lg" role="progressbar" aria-valuenow={clamped} aria-valuemin={0} aria-valuemax={100} aria-label="Path progress">
      <div className="flex items-center justify-between text-sm">
        <span className="font-medium text-navy">
          {completed} of {total} steps completed
        </span>
        <span className="font-semibold text-electric-blue">{Math.round(clamped)}%</span>
      </div>
      <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-gray-200">
        <div
          className="h-full rounded-full bg-electric-blue transition-all duration-500"
          style={{ width: `${clamped}%` }}
        />
      </div>
    </div>
  );
}
