import { describe, it, expect, vi } from "vitest";
import { screen } from "@testing-library/react";
import { renderWithProviders } from "@/test/test-utils";
import { StepContingencies } from "../step-contingencies";

vi.mock("@/hooks/use-paths", () => ({
  useApplyContingency: () => ({ mutate: vi.fn(), isPending: false }),
}));

describe("StepContingencies", () => {
  it("returns null for empty contingencies", () => {
    const { container } = renderWithProviders(
      <StepContingencies pathId="p-1" stepId="s-1" contingencies={[]} />
    );
    expect(container.firstChild).toBeNull();
  });

  it("renders contingency options", () => {
    const contingencies = [
      { id: "c-1", title: "Option A", description: "Description A" },
      { id: "c-2", title: "Option B", description: null },
    ];
    renderWithProviders(
      <StepContingencies pathId="p-1" stepId="s-1" contingencies={contingencies} />
    );
    expect(screen.getByText("Option A")).toBeInTheDocument();
    expect(screen.getByText("Description A")).toBeInTheDocument();
    expect(screen.getByText("Option B")).toBeInTheDocument();
    expect(screen.getAllByText("Apply")).toHaveLength(2);
  });
});
