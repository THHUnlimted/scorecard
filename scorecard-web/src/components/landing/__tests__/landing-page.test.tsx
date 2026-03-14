import { describe, it, expect, vi } from "vitest";
import { screen } from "@testing-library/react";
import { renderWithProviders } from "@/test/test-utils";
import LandingPage from "../landing-page";

vi.mock("gsap", () => ({
  default: {
    registerPlugin: vi.fn(),
    to: vi.fn(),
    set: vi.fn(),
    context: vi.fn(() => ({ revert: vi.fn() })),
    timeline: vi.fn(() => ({ to: vi.fn() })),
  },
}));
vi.mock("gsap/ScrollTrigger", () => ({
  ScrollTrigger: { create: vi.fn() },
}));
vi.mock("gsap/ScrollToPlugin", () => ({ ScrollToPlugin: {} }));
vi.mock("@/lib/scroll-utils", () => ({ scrollToSection: vi.fn() }));
vi.mock("@/hooks/use-reduced-motion", () => ({ useReducedMotion: () => false }));
vi.mock("@/hooks/use-gsap-context", () => ({ useGsapContext: vi.fn() }));

describe("LandingPage", () => {
  it("renders all section ids", () => {
    renderWithProviders(<LandingPage />);
    expect(document.getElementById("hero")).toBeInTheDocument();
    expect(document.getElementById("diagnostic")).toBeInTheDocument();
    expect(document.getElementById("simulator")).toBeInTheDocument();
    expect(document.getElementById("disputes")).toBeInTheDocument();
    expect(document.getElementById("cards")).toBeInTheDocument();
    expect(document.getElementById("stats")).toBeInTheDocument();
    expect(document.getElementById("cta")).toBeInTheDocument();
  });

  it("renders nav", () => {
    renderWithProviders(<LandingPage />);
    const scorecardTexts = screen.getAllByText("Scorecard");
    expect(scorecardTexts.length).toBeGreaterThanOrEqual(1);
  });

  it("renders footer", () => {
    renderWithProviders(<LandingPage />);
    expect(screen.getByText(/All rights reserved/)).toBeInTheDocument();
  });

  it("renders hero", () => {
    renderWithProviders(<LandingPage />);
    expect(screen.getByText("Decoded.")).toBeInTheDocument();
  });
});
