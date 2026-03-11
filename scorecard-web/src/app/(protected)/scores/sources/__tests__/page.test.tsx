import { render, screen } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import ScoreSourcesPage from "../page";
import { SCORE_SOURCE_DETAILS } from "@/lib/score-source-details";

describe("ScoreSourcesPage", () => {
  it("renders all 6 score sources", () => {
    render(<ScoreSourcesPage />);
    const visitLinks = screen.getAllByText("Visit Site");
    expect(visitLinks).toHaveLength(SCORE_SOURCE_DETAILS.length);
    for (const source of SCORE_SOURCE_DETAILS) {
      expect(screen.getByText(source.description)).toBeInTheDocument();
    }
  });

  it("shows Free and Paid badges correctly", () => {
    render(<ScoreSourcesPage />);
    const freeSources = SCORE_SOURCE_DETAILS.filter((s) => s.isFree);
    const paidSources = SCORE_SOURCE_DETAILS.filter((s) => !s.isFree);
    const freeBadges = screen.getAllByText("Free");
    const paidBadges = screen.getAllByText("Paid");
    expect(freeBadges).toHaveLength(freeSources.length);
    expect(paidBadges).toHaveLength(paidSources.length);
  });

  it("renders external links with target=_blank and rel=noopener noreferrer", () => {
    render(<ScoreSourcesPage />);
    const visitLinks = screen.getAllByText("Visit Site");
    for (const link of visitLinks) {
      expect(link).toHaveAttribute("target", "_blank");
      expect(link).toHaveAttribute("rel", "noopener noreferrer");
    }
  });

  it("displays FICO 8 recommendation callout", () => {
    render(<ScoreSourcesPage />);
    expect(
      screen.getByText("We recommend FICO 8 scores")
    ).toBeInTheDocument();
  });
});
