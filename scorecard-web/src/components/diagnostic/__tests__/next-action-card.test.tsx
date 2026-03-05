import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { NextActionCard } from "../next-action-card";

describe("NextActionCard", () => {
  it("renders action text", () => {
    render(
      <NextActionCard
        action="Pay down Chase Sapphire balance"
        hasActivePath={false}
        primaryDragFactor="credit_utilization"
      />
    );
    expect(screen.getByText("Pay down Chase Sapphire balance")).toBeInTheDocument();
  });

  it("renders Simulate Impact link to /credit-builder/simulate", () => {
    render(
      <NextActionCard
        action="Some action"
        hasActivePath={false}
        primaryDragFactor="credit_utilization"
      />
    );
    const link = screen.getByRole("link", { name: /simulate impact/i });
    expect(link).toHaveAttribute("href", "/credit-builder/simulate");
  });

  it("shows Go to Step when hasActivePath is true", () => {
    render(
      <NextActionCard
        action="Some action"
        hasActivePath={true}
        primaryDragFactor="credit_utilization"
      />
    );
    const link = screen.getByRole("link", { name: /go to step/i });
    expect(link).toHaveAttribute("href", "/credit-builder/paths");
  });

  it("hides Go to Step when hasActivePath is false", () => {
    render(
      <NextActionCard
        action="Some action"
        hasActivePath={false}
        primaryDragFactor="credit_utilization"
      />
    );
    expect(screen.queryByRole("link", { name: /go to step/i })).not.toBeInTheDocument();
  });

  it("renders nothing when action is empty", () => {
    const { container } = render(
      <NextActionCard
        action=""
        hasActivePath={false}
        primaryDragFactor="credit_utilization"
      />
    );
    expect(container.innerHTML).toBe("");
  });
});
