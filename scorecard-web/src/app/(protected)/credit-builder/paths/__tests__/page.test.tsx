/* eslint-disable @typescript-eslint/no-explicit-any */
import { describe, it, expect, vi, beforeEach } from "vitest";
import { screen } from "@testing-library/react";
import { renderWithProviders } from "@/test/test-utils";

// Mock hooks before importing the page component
vi.mock("@/hooks/use-paths", () => ({
  usePaths: vi.fn(),
}));

vi.mock("@/stores/use-path-store", () => ({
  usePathStore: vi.fn(() => ({
    activePathId: null,
    setActivePathId: vi.fn(),
  })),
}));

import PathSelectionPage from "../page";
import { usePaths } from "@/hooks/use-paths";

const mockUsePaths = vi.mocked(usePaths);

describe("PathSelectionPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders loading state", () => {
    mockUsePaths.mockReturnValue({
      data: undefined,
      isPending: true,
      isError: false,
      error: null,
      refetch: vi.fn(),
    } as any);

    renderWithProviders(<PathSelectionPage />);
    expect(screen.getByText("Credit Builder")).toBeInTheDocument();
  });

  it("renders empty state when no paths", () => {
    mockUsePaths.mockReturnValue({
      data: { paths: [] },
      isPending: false,
      isError: false,
      error: null,
      refetch: vi.fn(),
    } as any);

    renderWithProviders(<PathSelectionPage />);
    expect(screen.getByText("No paths generated yet")).toBeInTheDocument();
  });

  it("renders path cards when data is available", () => {
    mockUsePaths.mockReturnValue({
      data: {
        paths: [
          {
            id: "path-1",
            strategy: "recommended",
            title: "Balanced Improvement Path",
            estimated_timeline_days: 90,
            estimated_score_impact_low: 20,
            estimated_score_impact_high: 50,
            steps: [{ id: "s1" }],
            status: "active",
            tradeoffs: null,
          },
        ],
      },
      isPending: false,
      isError: false,
      error: null,
      refetch: vi.fn(),
    } as any);

    renderWithProviders(<PathSelectionPage />);
    expect(screen.getByText("Balanced Improvement Path")).toBeInTheDocument();
    expect(screen.getByText("1 steps")).toBeInTheDocument();
  });
});
