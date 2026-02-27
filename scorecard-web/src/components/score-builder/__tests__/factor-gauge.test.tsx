import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { FactorGauge } from "../factor-gauge";

describe("FactorGauge", () => {
  it("renders with valid range", () => {
    const { container } = render(
      <FactorGauge
        value={650}
        gaugeMin={300}
        gaugeMax={850}
        approvalZoneMin={670}
        approvalZoneMax={850}
      />
    );
    expect(container.firstChild).not.toBeNull();
  });

  it("has correct aria-label", () => {
    render(
      <FactorGauge
        value={650}
        gaugeMin={300}
        gaugeMax={850}
        approvalZoneMin={670}
        approvalZoneMax={850}
      />
    );
    // pin at (650-300)/(850-300)*100 = 63.6%
    expect(screen.getByLabelText(/gauge showing value at 64%/i)).toBeInTheDocument();
  });

  it("returns null for invalid range (gaugeMin >= gaugeMax)", () => {
    const { container } = render(
      <FactorGauge
        value={50}
        gaugeMin={100}
        gaugeMax={100}
        approvalZoneMin={50}
        approvalZoneMax={100}
      />
    );
    expect(container.firstChild).toBeNull();
  });
});
