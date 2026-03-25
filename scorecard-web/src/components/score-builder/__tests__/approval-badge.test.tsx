import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { ApprovalBadge } from "../approval-badge";

describe("ApprovalBadge", () => {
  it.each([
    ["Outstanding", "from-emerald-500"],
    ["Very Good", "from-electric-blue"],
    ["Good", "from-amber-gold"],
    ["Fair", "from-gray-400"],
  ] as const)("renders %s level with correct color class", (level, expectedClass) => {
    const { container } = render(<ApprovalBadge level={level} />);
    const badge = container.firstChild as HTMLElement;
    expect(badge.textContent).toBe(level);
    expect(badge.className).toContain(expectedClass);
  });

  it("has correct aria-label", () => {
    render(<ApprovalBadge level="Outstanding" />);
    expect(screen.getByLabelText("Approval level: Outstanding")).toBeInTheDocument();
  });
});
