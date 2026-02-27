import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { HeroCard } from "../hero-card";

describe("HeroCard", () => {
  it("renders brand and product name", () => {
    render(
      <HeroCard
        brand="Capital One"
        name="Venture Rewards"
        approvalLevel="Very Good"
        offerUrl="#"
      />
    );
    expect(screen.getByText("Capital One")).toBeInTheDocument();
    expect(screen.getByText("Venture Rewards")).toBeInTheDocument();
  });

  it("renders approval badge", () => {
    render(
      <HeroCard
        brand="Chase"
        name="Sapphire"
        approvalLevel="Outstanding"
        offerUrl="#"
      />
    );
    expect(screen.getByText("Outstanding")).toBeInTheDocument();
  });

  it("renders View Offer link with correct aria-label", () => {
    render(
      <HeroCard
        brand="Chase"
        name="Sapphire"
        approvalLevel="Good"
        offerUrl="https://example.com"
      />
    );
    const link = screen.getByRole("link", { name: /view offer/i });
    expect(link).toHaveAttribute("href", "https://example.com");
  });
});
