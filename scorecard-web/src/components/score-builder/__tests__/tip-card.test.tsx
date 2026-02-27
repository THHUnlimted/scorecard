import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { TipCard } from "../tip-card";

describe("TipCard", () => {
  it("renders tip text", () => {
    render(<TipCard text="Pay down your balance to improve utilization" />);
    expect(
      screen.getByText("Pay down your balance to improve utilization")
    ).toBeInTheDocument();
  });

  it("renders the Tip heading", () => {
    render(<TipCard text="Some tip" />);
    expect(screen.getByText("Tip")).toBeInTheDocument();
  });
});
