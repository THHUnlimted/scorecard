import { describe, it, expect, vi, beforeEach } from "vitest";
import { screen } from "@testing-library/react";
import { renderWithProviders } from "@/test/test-utils";

const mockUsePathname = vi.fn().mockReturnValue("/home");

vi.mock("next/navigation", () => ({
  useRouter: () => ({
    push: vi.fn(),
    replace: vi.fn(),
    back: vi.fn(),
    prefetch: vi.fn(),
  }),
  usePathname: () => mockUsePathname(),
  useSearchParams: () => new URLSearchParams(),
  useParams: () => ({}),
}));

vi.mock("@/stores/use-onboarding-store", () => ({
  useOnboardingStore: vi.fn(),
}));

vi.mock("@/components/notifications/notification-badge", () => ({
  NotificationBadge: () => <div data-testid="notification-badge" />,
}));

import { useOnboardingStore } from "@/stores/use-onboarding-store";
import { GlassmorphismTabbar } from "../glassmorphism-tabbar";

const mockOnboardingState = (onboardingComplete: boolean) => {
  vi.mocked(useOnboardingStore).mockImplementation((selector) =>
    selector({
      onboardingComplete,
      currentSlide: 0,
      scoreSource: null,
      scoreValue: null,
      scoringModel: null,
      bureau: null,
      accounts: [],
      goalType: null,
      setSlide: vi.fn(),
      setScoreSource: vi.fn(),
      setScoreValue: vi.fn(),
      setScoringModel: vi.fn(),
      setBureau: vi.fn(),
      addAccount: vi.fn(),
      removeAccount: vi.fn(),
      setGoalType: vi.fn(),
      completeOnboarding: vi.fn(),
      reset: vi.fn(),
    })
  );
};

beforeEach(() => {
  mockOnboardingState(true);
  mockUsePathname.mockReturnValue("/home");
});

describe("GlassmorphismTabbar", () => {
  it("renders 5 tab labels", () => {
    renderWithProviders(<GlassmorphismTabbar />);
    expect(screen.getByText("Profile")).toBeInTheDocument();
    expect(screen.getByText("Home")).toBeInTheDocument();
    expect(screen.getByText("Auto")).toBeInTheDocument();
    expect(screen.getByText("Cards")).toBeInTheDocument();
    expect(screen.getByText("Loans")).toBeInTheDocument();
  });

  it("highlights active tab based on pathname", () => {
    mockUsePathname.mockReturnValue("/auto");
    renderWithProviders(<GlassmorphismTabbar />);
    const autoLink = screen.getByText("Auto").closest("a");
    expect(autoLink).toHaveAttribute("aria-current", "page");

    const homeLink = screen.getByText("Home").closest("a");
    expect(homeLink).not.toHaveAttribute("aria-current");
  });

  it("tab links have correct href values", () => {
    renderWithProviders(<GlassmorphismTabbar />);
    expect(screen.getByText("Profile").closest("a")).toHaveAttribute("href", "/profile");
    expect(screen.getByText("Home").closest("a")).toHaveAttribute("href", "/home");
    expect(screen.getByText("Auto").closest("a")).toHaveAttribute("href", "/auto");
    expect(screen.getByText("Cards").closest("a")).toHaveAttribute("href", "/cards/recommendations");
    expect(screen.getByText("Loans").closest("a")).toHaveAttribute("href", "/loans");
  });

  it("is hidden during onboarding", () => {
    mockOnboardingState(false);
    const { container } = renderWithProviders(<GlassmorphismTabbar />);
    expect(container.innerHTML).toBe("");
  });
});
