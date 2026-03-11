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

vi.mock("@/hooks/use-notifications", () => ({
  useUnreadCount: () => ({ data: { count: 0 } }),
}));

vi.mock("@/components/notifications/notification-dropdown", () => ({
  NotificationDropdown: () => <div data-testid="notification-dropdown" />,
}));

import { useOnboardingStore } from "@/stores/use-onboarding-store";
import { AppHeader } from "../app-header";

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

describe("AppHeader", () => {
  it("shows correct title for /home", () => {
    renderWithProviders(<AppHeader />);
    expect(screen.getByText("Scorecard")).toBeInTheDocument();
  });

  it("shows correct title for /cards/recommendations", () => {
    mockUsePathname.mockReturnValue("/cards/recommendations");
    renderWithProviders(<AppHeader />);
    expect(screen.getByText("Offers")).toBeInTheDocument();
  });

  it("shows correct title for /credit-builder/diagnostic", () => {
    mockUsePathname.mockReturnValue("/credit-builder/diagnostic");
    renderWithProviders(<AppHeader />);
    expect(screen.getByText("Credit Builder")).toBeInTheDocument();
  });

  it("shows correct title for /auto", () => {
    mockUsePathname.mockReturnValue("/auto");
    renderWithProviders(<AppHeader />);
    expect(screen.getByText("Auto Center")).toBeInTheDocument();
  });

  it("renders NotificationBadge", () => {
    renderWithProviders(<AppHeader />);
    expect(screen.getByLabelText("Notifications")).toBeInTheDocument();
  });

  it("is hidden during onboarding", () => {
    mockOnboardingState(false);
    const { container } = renderWithProviders(<AppHeader />);
    expect(container.innerHTML).toBe("");
  });
});
