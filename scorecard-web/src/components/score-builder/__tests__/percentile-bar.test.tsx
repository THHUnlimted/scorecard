import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { PercentileBar } from "../percentile-bar";

describe("PercentileBar", () => {
  it("renders correct number of active blocks", () => {
    const { container } = render(
      <PercentileBar percentile={62} text="62% of applicants" />
    );
    // 62 / 10 = 6.2 → rounds to 6
    const blocks = container.querySelectorAll(".bg-electric-blue");
    expect(blocks).toHaveLength(6);
  });

  it("renders percentile text", () => {
    render(<PercentileBar percentile={45} text="45% had lower scores" />);
    expect(screen.getByText("45% had lower scores")).toBeInTheDocument();
  });

  it("clamps blocks between 0 and 10", () => {
    const { container } = render(
      <PercentileBar percentile={150} text="overflow" />
    );
    const blocks = container.querySelectorAll(".bg-electric-blue");
    expect(blocks).toHaveLength(10);
  });

  it("has correct aria-label", () => {
    render(<PercentileBar percentile={75} text="test" />);
    expect(screen.getByLabelText("Percentile: 75%")).toBeInTheDocument();
  });
});
