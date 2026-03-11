import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { renderWithProviders } from "@/test/test-utils";
import { CreditFactorRow } from "../credit-factor-row";

describe("CreditFactorRow", () => {
  it("renders factor name, impact badge, and grade letter", () => {
    renderWithProviders(
      <CreditFactorRow name="Payment History" impact="high" grade="A" />
    );

    expect(screen.getByText("Payment History")).toBeInTheDocument();
    expect(screen.getByText("HIGH")).toBeInTheDocument();
    expect(screen.getByText("A")).toBeInTheDocument();
  });

  it("applies correct impact badge styles", () => {
    renderWithProviders(
      <CreditFactorRow name="Credit Mix" impact="low" grade="C" />
    );

    const badge = screen.getByText("LOW");
    expect(badge.className).toContain("bg-[#d1ecf1]");
    expect(badge.className).toContain("text-[#0c5460]");
  });

  it("applies correct grade colors", () => {
    const { rerender } = renderWithProviders(
      <CreditFactorRow name="Test" impact="high" grade="A" />
    );

    expect(screen.getByText("A").className).toContain("text-[#22AA44]");

    rerender(
      <CreditFactorRow name="Test" impact="high" grade="F" />
    );

    expect(screen.getByText("F").className).toContain("text-[#DD4444]");
  });
});
