"use client";

interface ScoreGoalProps {
  currentScore: number;
  targetScore: number;
  scoringModel: string;
}

export function ScoreGoal({ currentScore, targetScore, scoringModel }: ScoreGoalProps) {
  const min = 300;
  const progressPct = Math.min(
    100,
    Math.max(0, ((currentScore - min) / (targetScore - min)) * 100)
  );

  return (
    <div className="rounded-card bg-white p-4 shadow-lg" aria-label="Score goal progress">
      <div className="flex items-center justify-between text-sm">
        <div>
          <span className="font-display text-xl font-bold text-navy">
            {currentScore}
          </span>
          <span className="ml-1 text-xs text-gray-400">current</span>
        </div>
        <svg
          className="h-4 w-4 text-gray-300"
          fill="none"
          viewBox="0 0 24 24"
          strokeWidth={2}
          stroke="currentColor"
          aria-hidden="true"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            d="M13.5 4.5L21 12m0 0l-7.5 7.5M21 12H3"
          />
        </svg>
        <div className="text-right">
          <span className="font-display text-xl font-bold text-electric-blue">
            {targetScore}
          </span>
          <span className="ml-1 text-xs text-gray-400">target</span>
        </div>
      </div>
      <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-gray-200">
        <div
          className="h-full rounded-full bg-gradient-to-r from-electric-blue to-electric-blue-light transition-all duration-500"
          style={{ width: `${progressPct}%` }}
        />
      </div>
      <p className="mt-1 text-center text-[10px] text-gray-400">
        {scoringModel}
      </p>
    </div>
  );
}
