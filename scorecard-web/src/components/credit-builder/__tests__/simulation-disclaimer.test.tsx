import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { SimulationDisclaimer } from "../simulation-disclaimer";

describe("SimulationDisclaimer", () => {
  it("renders the disclaimer text", () => {
    render(<SimulationDisclaimer text="This is a test disclaimer" />);
    expect(screen.getByText("This is a test disclaimer")).toBeInTheDocument();
  });

  it("has role=alert for accessibility", () => {
    render(<SimulationDisclaimer text="Alert text" />);
    expect(screen.getByRole("alert")).toBeInTheDocument();
  });
});
