import { describe, it, expect, vi } from "vitest";
import { screen } from "@testing-library/react";
import { renderWithProviders } from "@/test/test-utils";
import LandingDiagnostic from "../landing-diagnostic";

vi.mock("gsap", () => ({
  default: {
    registerPlugin: vi.fn(),
    to: vi.fn(),
    set: vi.fn(),
    context: vi.fn(() => ({ revert: vi.fn() })),
  },
}));
vi.mock("gsap/ScrollTrigger", () => ({
  ScrollTrigger: { create: vi.fn() },
}));
vi.mock("@/hooks/use-reduced-motion", () => ({ useReducedMotion: () => false }));
vi.mock("@/hooks/use-gsap-context", () => ({ useGsapContext: vi.fn() }));

describe("LandingDiagnostic", () => {
  it("renders heading", () => {
    renderWithProviders(<LandingDiagnostic />);
    expect(
      screen.getByText("Instant Credit Diagnostic")
    ).toBeInTheDocument();
  });

  it("renders gauge SVG with circle elements", () => {
    renderWithProviders(<LandingDiagnostic />);
    const svg = document.querySelector("svg");
    expect(svg).toBeInTheDocument();
    const circles = svg?.querySelectorAll("circle");
    expect(circles?.length).toBeGreaterThanOrEqual(2);
  });

  it("renders 5 factor badge labels", () => {
    renderWithProviders(<LandingDiagnostic />);
    expect(screen.getByText("Payment History")).toBeInTheDocument();
    expect(screen.getByText("Utilization")).toBeInTheDocument();
    expect(screen.getByText("Credit Age")).toBeInTheDocument();
    expect(screen.getByText("Credit Mix")).toBeInTheDocument();
    expect(screen.getByText("Inquiries")).toBeInTheDocument();
  });
});
