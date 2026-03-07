import { vi, describe, it, expect } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { ProductFilterBar, type SortOption } from "../product-filter-bar";

function renderBar(overrides: Partial<{
  selectedCategory: string;
  onCategoryChange: (c: string) => void;
  sortBy: SortOption;
  onSortChange: (s: SortOption) => void;
}> = {}) {
  const props = {
    selectedCategory: "",
    onCategoryChange: vi.fn(),
    sortBy: "best_match" as SortOption,
    onSortChange: vi.fn(),
    ...overrides,
  };
  return { ...render(<ProductFilterBar {...props} />), props };
}

describe("ProductFilterBar", () => {
  it("renders all category tabs", () => {
    renderBar();
    expect(screen.getByText("All")).toBeInTheDocument();
    expect(screen.getByText("Travel")).toBeInTheDocument();
    expect(screen.getByText("Cash Back")).toBeInTheDocument();
    expect(screen.getByText("Secured")).toBeInTheDocument();
  });

  it("highlights active tab", () => {
    renderBar({ selectedCategory: "travel" });
    const travelTab = screen.getByText("Travel");
    expect(travelTab.className).toContain("bg-electric-blue");
  });

  it("calls handler when category clicked", () => {
    const { props } = renderBar();
    fireEvent.click(screen.getByText("Travel"));
    expect(props.onCategoryChange).toHaveBeenCalledWith("travel");
  });

  it("sort dropdown changes value", () => {
    const { props } = renderBar();
    const select = screen.getByLabelText("Sort recommendations");
    fireEvent.change(select, { target: { value: "lowest_fee" } });
    expect(props.onSortChange).toHaveBeenCalledWith("lowest_fee");
  });
});
