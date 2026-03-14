import { describe, it, expect } from "vitest";
import { renderWithProviders } from "@/test/test-utils";
import ComboScore from "../combo-score";

describe("ComboScore", () => {
  it("renders correct number of digit strips", () => {
    const { container } = renderWithProviders(
      <ComboScore digits={[7, 4, 2]} triggered={false} />
    );
    // Each digit gets a wrapper div.h-16.w-12.overflow-hidden
    const strips = container.querySelectorAll("div.h-16.w-12.overflow-hidden");
    expect(strips.length).toBe(3);
  });

  it("each strip has 0-9 spans", () => {
    const { container } = renderWithProviders(
      <ComboScore digits={[7, 4, 2]} triggered={false} />
    );
    const strips = container.querySelectorAll("div.h-16.w-12.overflow-hidden");
    strips.forEach((strip) => {
      const spans = strip.querySelectorAll("span");
      expect(spans.length).toBe(10);
      spans.forEach((span, i) => {
        expect(span.textContent).toBe(String(i));
      });
    });
  });
});
