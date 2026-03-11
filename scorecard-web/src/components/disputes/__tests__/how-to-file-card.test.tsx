import { render, screen } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import { HowToFileCard } from "../how-to-file-card";

describe("HowToFileCard", () => {
  it("renders bureau-specific portal link for known bureau", () => {
    render(<HowToFileCard bureau="experian" />);
    const link = screen.getByText("Experian dispute portal");
    expect(link).toHaveAttribute("target", "_blank");
    expect(link).toHaveAttribute("rel", "noopener noreferrer");
    expect(link.getAttribute("href")).toContain("experian.com");
  });

  it("renders generic fallback for unknown bureau", () => {
    render(<HowToFileCard bureau="unknown_bureau" />);
    expect(
      screen.getByText(/Download your dispute letter and submit it/)
    ).toBeInTheDocument();
    expect(screen.queryByText("dispute portal")).not.toBeInTheDocument();
  });

  it("shows numbered steps for known bureau", () => {
    render(<HowToFileCard bureau="equifax" />);
    expect(screen.getByText("1")).toBeInTheDocument();
    expect(screen.getByText("2")).toBeInTheDocument();
    expect(screen.getByText("3")).toBeInTheDocument();
  });
});
