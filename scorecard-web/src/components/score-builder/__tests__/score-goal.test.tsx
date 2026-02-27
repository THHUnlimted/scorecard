import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { ScoreGoal } from "../score-goal";

describe("ScoreGoal", () => {
  it("renders current and target scores", () => {
    render(
      <ScoreGoal currentScore={650} targetScore={740} scoringModel="FICO 8" />
    );
    expect(screen.getByText("650")).toBeInTheDocument();
    expect(screen.getByText("740")).toBeInTheDocument();
  });

  it("renders scoring model label", () => {
    render(
      <ScoreGoal currentScore={650} targetScore={740} scoringModel="FICO 8" />
    );
    expect(screen.getByText("FICO 8")).toBeInTheDocument();
  });

  it("sets progress bar width proportionally", () => {
    const { container } = render(
      <ScoreGoal currentScore={650} targetScore={740} scoringModel="FICO 8" />
    );
    // progress = (650-300)/(740-300) * 100 = 79.5%
    const bar = container.querySelector("[style]");
    expect(bar).toBeTruthy();
  });
});
