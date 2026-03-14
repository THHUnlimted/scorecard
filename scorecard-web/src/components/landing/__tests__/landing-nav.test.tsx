import { describe, it, expect, vi } from "vitest";
import { screen } from "@testing-library/react";
import { renderWithProviders } from "@/test/test-utils";
import LandingNav from "../landing-nav";

vi.mock("gsap", () => ({
  default: { registerPlugin: vi.fn(), to: vi.fn(), set: vi.fn() },
}));
vi.mock("gsap/ScrollTrigger", () => ({ ScrollTrigger: {} }));
vi.mock("gsap/ScrollToPlugin", () => ({ ScrollToPlugin: {} }));
vi.mock("@/lib/scroll-utils", () => ({ scrollToSection: vi.fn() }));

describe("LandingNav", () => {
  it("renders 4 section links", () => {
    renderWithProviders(<LandingNav />);
    expect(screen.getByText("Diagnostic")).toBeInTheDocument();
    expect(screen.getByText("Simulator")).toBeInTheDocument();
    expect(screen.getByText("Disputes")).toBeInTheDocument();
    expect(screen.getByText("Cards")).toBeInTheDocument();
  });

  it("renders Log In link to /sign-in", () => {
    renderWithProviders(<LandingNav />);
    const links = screen.getAllByText("Log In");
    const desktopLink = links.find(
      (el) => el.closest("a")?.getAttribute("href") === "/sign-in"
    );
    expect(desktopLink).toBeInTheDocument();
  });

  it("renders Get Started button", () => {
    renderWithProviders(<LandingNav />);
    const buttons = screen.getAllByText("Get Started");
    expect(buttons.length).toBeGreaterThan(0);
  });

  it("mobile menu toggle has aria-expanded", () => {
    renderWithProviders(<LandingNav />);
    const toggle = screen.getByLabelText("Toggle menu");
    expect(toggle).toHaveAttribute("aria-expanded", "false");
  });

  it("mobile menu starts closed", () => {
    renderWithProviders(<LandingNav />);
    const toggle = screen.getByLabelText("Toggle menu");
    expect(toggle.getAttribute("aria-expanded")).toBe("false");
  });
});
