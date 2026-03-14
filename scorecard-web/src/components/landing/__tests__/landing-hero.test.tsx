import { describe, it, expect, vi } from "vitest";
import { screen } from "@testing-library/react";
import { renderWithProviders } from "@/test/test-utils";
import LandingHero from "../landing-hero";

vi.mock("gsap", () => ({
  default: {
    registerPlugin: vi.fn(),
    to: vi.fn(),
    set: vi.fn(),
    context: vi.fn(() => ({ revert: vi.fn() })),
  },
}));
vi.mock("gsap/ScrollTrigger", () => ({ ScrollTrigger: {} }));
vi.mock("gsap/ScrollToPlugin", () => ({ ScrollToPlugin: {} }));
vi.mock("@/lib/scroll-utils", () => ({ scrollToSection: vi.fn() }));
vi.mock("@/hooks/use-reduced-motion", () => ({ useReducedMotion: () => false }));
vi.mock("@/hooks/use-gsap-context", () => ({ useGsapContext: vi.fn() }));

describe("LandingHero", () => {
  it('renders "Your score." and "Decoded." text', () => {
    renderWithProviders(<LandingHero />);
    expect(screen.getByText(/Your score\./)).toBeInTheDocument();
    expect(screen.getByText("Decoded.")).toBeInTheDocument();
  });

  it("renders subtitle text", () => {
    renderWithProviders(<LandingHero />);
    expect(
      screen.getByText(/AI-powered credit diagnostics/)
    ).toBeInTheDocument();
  });

  it("renders 2 CTA buttons", () => {
    renderWithProviders(<LandingHero />);
    expect(screen.getByText("Start Free")).toBeInTheDocument();
    expect(screen.getByText("See It Work")).toBeInTheDocument();
  });

  it("renders 6 floating cards", () => {
    renderWithProviders(<LandingHero />);
    const cards = document.querySelectorAll('[aria-hidden="true"]');
    expect(cards.length).toBe(6);
  });
});
