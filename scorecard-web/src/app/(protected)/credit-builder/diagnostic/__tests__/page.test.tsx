import { describe, it, expect, vi, beforeEach } from "vitest";
import { screen } from "@testing-library/react";
import { renderWithProviders } from "@/test/test-utils";
import { MOCK_DIAGNOSTIC_REPORT } from "@/lib/diagnostic-data.mock";
import DiagnosticPage from "../page";

// ─── Mocks ──────────────────────────────────────────────────────

const mockRefreshMutate = vi.fn();

vi.mock("@/hooks/use-diagnostic", () => ({
  useDiagnostic: vi.fn(),
  useDiagnosticRefresh: vi.fn(() => ({
    mutate: mockRefreshMutate,
    isPending: false,
  })),
}));

vi.mock("@/hooks/use-scores", () => ({
  useLatestScores: vi.fn(() => ({
    data: { scores: [{ score_value: 680 }], total: 1 },
  })),
}));

vi.mock("@/stores/use-path-store", () => ({
  usePathStore: vi.fn((selector: (s: { activePathId: string | null }) => unknown) =>
    selector({ activePathId: null })
  ),
}));

vi.mock("@/stores/use-diagnostic-store", () => ({
  useDiagnosticStore: vi.fn(() => ({
    selectedFactor: null,
    setSelectedFactor: vi.fn(),
  })),
}));

// Re-import the mocked module so we can control return values per test
import { useDiagnostic } from "@/hooks/use-diagnostic";
const mockUseDiagnostic = vi.mocked(useDiagnostic);

describe("DiagnosticPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders loading skeleton when isLoading", () => {
    mockUseDiagnostic.mockReturnValue({
      data: undefined,
      isLoading: true,
      error: null,
      refetch: vi.fn(),
    } as unknown as ReturnType<typeof useDiagnostic>);

    const { container } = renderWithProviders(<DiagnosticPage />);
    const skeletons = container.querySelectorAll(".animate-pulse");
    expect(skeletons.length).toBe(3);
  });

  it("renders error state with retry", () => {
    mockUseDiagnostic.mockReturnValue({
      data: undefined,
      isLoading: false,
      error: new Error("Network error"),
      refetch: vi.fn(),
    } as unknown as ReturnType<typeof useDiagnostic>);

    renderWithProviders(<DiagnosticPage />);
    expect(screen.getByRole("alert")).toBeInTheDocument();
    expect(screen.getByText(/try again/i)).toBeInTheDocument();
  });

  it("renders 5 factor cards on success", () => {
    mockUseDiagnostic.mockReturnValue({
      data: MOCK_DIAGNOSTIC_REPORT,
      isLoading: false,
      error: null,
      refetch: vi.fn(),
    } as unknown as ReturnType<typeof useDiagnostic>);

    renderWithProviders(<DiagnosticPage />);
    // Each factor card has a button role
    const cards = screen.getAllByRole("button", { name: /factor card/i });
    expect(cards.length).toBe(5);
  });

  it("shows mock data disclaimer when user_id is mock", () => {
    mockUseDiagnostic.mockReturnValue({
      data: MOCK_DIAGNOSTIC_REPORT,
      isLoading: false,
      error: null,
      refetch: vi.fn(),
    } as unknown as ReturnType<typeof useDiagnostic>);

    renderWithProviders(<DiagnosticPage />);
    expect(screen.getByText(/sample data/i)).toBeInTheDocument();
  });

  it("renders next action card", () => {
    mockUseDiagnostic.mockReturnValue({
      data: MOCK_DIAGNOSTIC_REPORT,
      isLoading: false,
      error: null,
      refetch: vi.fn(),
    } as unknown as ReturnType<typeof useDiagnostic>);

    renderWithProviders(<DiagnosticPage />);
    expect(screen.getByText("Next Step")).toBeInTheDocument();
    expect(
      screen.getByText(MOCK_DIAGNOSTIC_REPORT.ranked_actions[0])
    ).toBeInTheDocument();
  });

  it("renders See cards link", () => {
    mockUseDiagnostic.mockReturnValue({
      data: MOCK_DIAGNOSTIC_REPORT,
      isLoading: false,
      error: null,
      refetch: vi.fn(),
    } as unknown as ReturnType<typeof useDiagnostic>);

    renderWithProviders(<DiagnosticPage />);
    const link = screen.getByRole("link", { name: /see cards/i });
    expect(link).toHaveAttribute("href", "/cards/recommendations");
  });
});
