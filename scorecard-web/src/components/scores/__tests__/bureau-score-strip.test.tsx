import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { renderWithProviders, userEvent } from "@/test/test-utils";
import { BureauScoreStrip } from "../bureau-score-strip";

const mockScores = [
  { bureau: "transunion" as const, score: 720, model: "FICO® 8", updatedLabel: "Updated Daily" },
  { bureau: "equifax" as const, score: 715, model: "FICO® 8", updatedLabel: "Updated Weekly" },
  { bureau: "experian" as const, score: 730, model: "FICO® Auto 8", updatedLabel: "Updated Daily" },
];

describe("BureauScoreStrip", () => {
  it("renders 3 bureau tabs with correct labels", () => {
    renderWithProviders(<BureauScoreStrip scores={mockScores} />);

    expect(screen.getByRole("tab", { name: "TransUnion" })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Equifax" })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Experian" })).toBeInTheDocument();
  });

  it("defaults to first non-null score bureau", () => {
    const scores = [
      { bureau: "transunion" as const, score: null, model: "FICO® 8", updatedLabel: "Updated Daily" },
      { bureau: "equifax" as const, score: 700, model: "FICO® 8", updatedLabel: "Updated Weekly" },
      { bureau: "experian" as const, score: 710, model: "FICO® 8", updatedLabel: "Updated Daily" },
    ];

    renderWithProviders(<BureauScoreStrip scores={scores} />);

    const equifaxTab = screen.getByRole("tab", { name: "Equifax" });
    expect(equifaxTab).toHaveAttribute("aria-selected", "true");
    expect(screen.getByText("700")).toBeInTheDocument();
  });

  it("switches panels on tab click", async () => {
    const user = userEvent.setup();
    renderWithProviders(<BureauScoreStrip scores={mockScores} />);

    expect(screen.getByText("720")).toBeInTheDocument();

    await user.click(screen.getByRole("tab", { name: "Experian" }));

    expect(screen.getByText("730")).toBeInTheDocument();
    expect(screen.getByText("FICO® Auto 8")).toBeInTheDocument();
  });

  it("shows dash for null scores", async () => {
    const user = userEvent.setup();
    const scores = [
      { bureau: "transunion" as const, score: 720, model: "FICO® 8", updatedLabel: "Updated Daily" },
      { bureau: "equifax" as const, score: null, model: "FICO® 8", updatedLabel: "Updated Weekly" },
    ];

    renderWithProviders(<BureauScoreStrip scores={scores} />);

    await user.click(screen.getByRole("tab", { name: "Equifax" }));

    expect(screen.getByText("—")).toBeInTheDocument();
  });
});
