/* eslint-disable @typescript-eslint/no-explicit-any */
import { describe, it, expect, vi, beforeEach } from "vitest";
import { screen } from "@testing-library/react";
import { renderWithProviders } from "@/test/test-utils";

// Mock hooks before importing the page component
vi.mock("@/hooks/use-accounts", () => ({
  useAccounts: vi.fn(),
}));

vi.mock("@/hooks/use-simulation", () => ({
  useSimulationHistory: vi.fn(),
  useRunSimulation: vi.fn(),
}));

vi.mock("@/stores/use-simulation-store", () => ({
  useSimulationStore: vi.fn(() => ({
    selectedAction: null,
    selectedAccounts: [],
    setAction: vi.fn(),
    setAccounts: vi.fn(),
  })),
}));

import SimulationPage from "../page";
import { useAccounts } from "@/hooks/use-accounts";
import { useSimulationHistory, useRunSimulation } from "@/hooks/use-simulation";

const mockUseAccounts = vi.mocked(useAccounts);
const mockUseHistory = vi.mocked(useSimulationHistory);
const mockUseRun = vi.mocked(useRunSimulation);

describe("SimulationPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockUseAccounts.mockReturnValue({
      data: { accounts: [] },
      isPending: false,
      isError: false,
      error: null,
      refetch: vi.fn(),
    } as any);
    mockUseHistory.mockReturnValue({
      data: { simulations: [] },
      isPending: false,
      isError: false,
      error: null,
      refetch: vi.fn(),
    } as any);
    mockUseRun.mockReturnValue({
      mutate: vi.fn(),
      isPending: false,
      isError: false,
      error: null,
    } as any);
  });

  it("renders the page header", () => {
    renderWithProviders(<SimulationPage />);
    expect(screen.getByText("Score Simulator")).toBeInTheDocument();
    expect(
      screen.getByText(
        "Estimate the impact of financial actions on your credit scores"
      )
    ).toBeInTheDocument();
  });

  it("renders action type buttons", () => {
    renderWithProviders(<SimulationPage />);
    expect(
      screen.getByLabelText("Select action: Pay Down Balance")
    ).toBeInTheDocument();
  });
});
