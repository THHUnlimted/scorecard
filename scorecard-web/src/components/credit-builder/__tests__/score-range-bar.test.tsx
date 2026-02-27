import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { ScoreRangeBar } from "../score-range-bar";

describe("ScoreRangeBar", () => {
  it("renders the scoring model name", () => {
    render(
      <ScoreRangeBar
        range={{
          scoring_model: "FICO 8",
          current_score: 650,
          estimated_low: 670,
          estimated_high: 700,
          change_low: 20,
          change_high: 50,
        }}
      />
    );
    expect(screen.getByText("FICO 8")).toBeInTheDocument();
  });

  it("shows green color for positive changes", () => {
    const { container } = render(
      <ScoreRangeBar
        range={{
          scoring_model: "FICO 8",
          current_score: 650,
          estimated_low: 670,
          estimated_high: 700,
          change_low: 20,
          change_high: 50,
        }}
      />
    );
    const changeText = container.querySelector(".text-green-600");
    expect(changeText).toBeTruthy();
  });

  it("shows red color for negative changes", () => {
    const { container } = render(
      <ScoreRangeBar
        range={{
          scoring_model: "FICO 8",
          current_score: 650,
          estimated_low: 620,
          estimated_high: 640,
          change_low: -30,
          change_high: -10,
        }}
      />
    );
    const changeText = container.querySelector(".text-red-600");
    expect(changeText).toBeTruthy();
  });
});
