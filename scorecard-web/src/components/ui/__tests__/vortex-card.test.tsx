import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { VortexCard } from "../vortex-card";

describe("VortexCard", () => {
  it("renders children content", () => {
    render(
      <VortexCard variant="blue">
        <p>Card content</p>
      </VortexCard>
    );
    expect(screen.getByText("Card content")).toBeInTheDocument();
  });

  it("applies variant-specific class", () => {
    const { container } = render(
      <VortexCard variant="amber">
        <p>Amber card</p>
      </VortexCard>
    );
    const card = container.firstChild as HTMLElement;
    expect(card.className).toContain("amber");
  });

  it("applies custom className", () => {
    const { container } = render(
      <VortexCard variant="purple" className="mt-4">
        <p>Content</p>
      </VortexCard>
    );
    const card = container.firstChild as HTMLElement;
    expect(card.className).toContain("mt-4");
  });

  it("handles onClick", async () => {
    const handleClick = vi.fn();
    render(
      <VortexCard variant="navy" onClick={handleClick}>
        <p>Clickable</p>
      </VortexCard>
    );
    await userEvent.click(screen.getByText("Clickable"));
    expect(handleClick).toHaveBeenCalledTimes(1);
  });
});
