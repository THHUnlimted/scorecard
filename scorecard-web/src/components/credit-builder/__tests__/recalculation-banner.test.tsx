import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { RecalculationBanner } from "../recalculation-banner";

const mockRecalculation = {
  id: "recalc-1",
  user_id: "user-1",
  trigger_type: "score_change",
  trigger_data: null,
  status: "completed",
  diff_summary: { summary: "Score improved by 10 points" },
  new_path_id: "new-path-1",
  old_path_id: "old-path-1",
  error_message: null,
  created_at: "2024-06-01T00:00:00Z",
};

describe("RecalculationBanner", () => {
  it("shows banner by default", () => {
    render(
      <RecalculationBanner recalculation={mockRecalculation} pathId="path-1" />
    );
    expect(screen.getByText("Your path was updated")).toBeInTheDocument();
    expect(screen.getByText("Score improved by 10 points")).toBeInTheDocument();
  });

  it("dismisses banner on button click", async () => {
    const user = userEvent.setup();
    render(
      <RecalculationBanner recalculation={mockRecalculation} pathId="path-1" />
    );
    const dismissBtn = screen.getByRole("button", { name: /dismiss/i });
    await user.click(dismissBtn);
    expect(screen.queryByText("Your path was updated")).not.toBeInTheDocument();
  });
});
