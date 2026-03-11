import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { renderWithProviders } from "@/test/test-utils";
import { UtilizationMeter } from "../utilization-meter";

describe("UtilizationMeter", () => {
  it("renders fill width proportional to used/limit", () => {
    renderWithProviders(<UtilizationMeter used={2500} limit={10000} />);

    const meter = screen.getByRole("meter");
    expect(meter).toHaveStyle({ width: "25%" });
  });

  it("applies green gradient for ≤30%", () => {
    renderWithProviders(<UtilizationMeter used={2000} limit={10000} />);

    const meter = screen.getByRole("meter");
    expect(meter.className).toContain("from-[#22AA44]");
    expect(meter.className).toContain("to-[#88CC44]");
  });

  it("applies red gradient for >50%", () => {
    renderWithProviders(<UtilizationMeter used={7500} limit={10000} />);

    const meter = screen.getByRole("meter");
    expect(meter.className).toContain("from-[#DD4444]");
    expect(meter.className).toContain("to-[#FF6666]");
  });

  it("shows percentage label when showLabel is true", () => {
    renderWithProviders(
      <UtilizationMeter used={3000} limit={10000} showLabel />
    );

    expect(screen.getByText("30%")).toBeInTheDocument();
  });

  it("renders 0% fill when limit is 0", () => {
    renderWithProviders(<UtilizationMeter used={500} limit={0} />);

    const meter = screen.getByRole("meter");
    expect(meter).toHaveStyle({ width: "0%" });
  });
});
