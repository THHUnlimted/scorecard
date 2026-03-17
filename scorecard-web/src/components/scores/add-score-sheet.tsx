"use client";

import { useState, useRef, useEffect } from "react";
import { useCreateScore } from "@/hooks/use-scores";

const SCORING_MODELS = [
  { value: "fico_8", label: "FICO\u00AE 8" },
  { value: "fico_5", label: "FICO\u00AE 5" },
  { value: "fico_4", label: "FICO\u00AE 4" },
  { value: "fico_2", label: "FICO\u00AE 2" },
  { value: "fico_auto_8", label: "FICO\u00AE Auto 8" },
  { value: "fico_bankcard_8", label: "FICO\u00AE Bankcard 8" },
  { value: "vantage_3", label: "VantageScore 3.0" },
  { value: "vantage_4", label: "VantageScore 4.0" },
] as const;

const bureauDisplayName: Record<string, string> = {
  transunion: "TransUnion",
  equifax: "Equifax",
  experian: "Experian",
};

interface AddScoreSheetProps {
  bureau: "transunion" | "equifax" | "experian";
  onClose: () => void;
}

export function AddScoreSheet({ bureau, onClose }: AddScoreSheetProps) {
  const [scoreValue, setScoreValue] = useState("");
  const [scoringModel, setScoringModel] = useState<string>(SCORING_MODELS[0].value);
  const inputRef = useRef<HTMLInputElement>(null);
  const createScore = useCreateScore();

  useEffect(() => {
    // Focus the score input on mount
    inputRef.current?.focus();
  }, []);

  const scoreNum = Number(scoreValue);
  const isValid = scoreValue !== "" && scoreNum >= 300 && scoreNum <= 850;

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!isValid) return;

    createScore.mutate(
      {
        bureau,
        scoring_model: scoringModel,
        score_value: scoreNum,
        source: "manual_entry",
      },
      {
        onSuccess: () => onClose(),
      }
    );
  }

  return (
    /* Overlay */
    <div
      className="fixed inset-0 flex items-end justify-center bg-black/40 backdrop-blur-[2px]"
      style={{ zIndex: 10000 }}
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
      data-testid="add-score-sheet"
    >
      {/* Sheet */}
      <div className="w-full max-w-md rounded-t-card bg-white px-6 pt-5 pb-8 shadow-xl animate-in slide-in-from-bottom duration-300">
        {/* Handle */}
        <div className="flex justify-center mb-4">
          <div className="w-10 h-1 rounded-full bg-[#ddd]" />
        </div>

        <h3 className="font-display font-[800] text-[22px] text-center mb-1">
          Add Score
        </h3>
        <p className="text-[13px] text-[#999] text-center mb-5">
          {bureauDisplayName[bureau]}
        </p>

        <form onSubmit={handleSubmit} className="space-y-4">
          {/* Score input */}
          <div>
            <label
              htmlFor="score-input"
              className="block text-[12px] font-semibold text-[#666] tracking-[0.3px] mb-1.5"
            >
              Credit Score
            </label>
            <input
              ref={inputRef}
              id="score-input"
              type="number"
              inputMode="numeric"
              min={300}
              max={850}
              placeholder="300 – 850"
              value={scoreValue}
              onChange={(e) => setScoreValue(e.target.value)}
              className="w-full rounded-xl border border-[#e0e0e0] bg-[#fafafa] px-4 py-3 text-[16px] font-medium text-black placeholder:text-[#ccc] focus:border-electric-blue focus:outline-none focus:ring-1 focus:ring-electric-blue transition-colors"
              data-testid="score-value-input"
            />
            {scoreValue !== "" && !isValid && (
              <p className="text-[11px] text-red-500 mt-1">
                Score must be between 300 and 850
              </p>
            )}
          </div>

          {/* Scoring model */}
          <div>
            <label
              htmlFor="model-select"
              className="block text-[12px] font-semibold text-[#666] tracking-[0.3px] mb-1.5"
            >
              Scoring Model
            </label>
            <select
              id="model-select"
              value={scoringModel}
              onChange={(e) => setScoringModel(e.target.value)}
              className="w-full rounded-xl border border-[#e0e0e0] bg-[#fafafa] px-4 py-3 text-[14px] font-medium text-black focus:border-electric-blue focus:outline-none focus:ring-1 focus:ring-electric-blue transition-colors appearance-none"
              data-testid="scoring-model-select"
            >
              {SCORING_MODELS.map((m) => (
                <option key={m.value} value={m.value}>
                  {m.label}
                </option>
              ))}
            </select>
          </div>

          {/* Submit */}
          <button
            type="submit"
            disabled={!isValid || createScore.isPending}
            className="w-full rounded-xl bg-electric-blue py-3.5 text-[15px] font-semibold text-white transition-opacity hover:opacity-90 active:opacity-80 disabled:opacity-40 disabled:cursor-not-allowed"
            data-testid="submit-score-btn"
          >
            {createScore.isPending ? "Saving\u2026" : "Save Score"}
          </button>
        </form>
      </div>
    </div>
  );
}
