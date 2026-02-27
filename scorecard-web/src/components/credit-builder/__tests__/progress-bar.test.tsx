import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { ProgressBar } from "../progress-bar";

describe("ProgressBar", () => {
  it("renders completed count and total", () => {
    render(<ProgressBar total={5} completed={3} percentComplete={60} />);
    expect(screen.getByText("3 of 5 steps completed")).toBeInTheDocument();
    expect(screen.getByText("60%")).toBeInTheDocument();
  });

  it("clamps percentage at 0", () => {
    render(<ProgressBar total={5} completed={0} percentComplete={-10} />);
    expect(screen.getByText("0%")).toBeInTheDocument();
    expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "0");
  });

  it("clamps percentage at 100", () => {
    render(<ProgressBar total={5} completed={5} percentComplete={120} />);
    expect(screen.getByText("100%")).toBeInTheDocument();
    expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "100");
  });
});
