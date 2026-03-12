import { describe, it, expect, vi, beforeEach } from "vitest";
import { renderWithProviders } from "@/test/test-utils";
import { screen } from "@testing-library/react";

// ─── Mocks ───────────────────────────────────────────────────────

const mockReplace = vi.fn();
let mockPathname = "/home";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn(), replace: mockReplace, back: vi.fn(), prefetch: vi.fn() }),
  usePathname: () => mockPathname,
  useSearchParams: () => new URLSearchParams(),
  useParams: () => ({}),
}));

let mockProfileData: unknown = undefined;
let mockIsLoading = false;

vi.mock("@/hooks/use-users", () => ({
  useUserProfile: () => ({
    data: mockProfileData,
    isLoading: mockIsLoading,
    error: null,
  }),
}));

let mockOnboardingComplete = false;
const { mockSetState } = vi.hoisted(() => ({
  mockSetState: vi.fn(),
}));

vi.mock("@/stores/use-onboarding-store", () => {
  const store = Object.assign(
    (selector: (s: { onboardingComplete: boolean }) => unknown) =>
      selector({ onboardingComplete: mockOnboardingComplete }),
    { setState: mockSetState },
  );
  return { useOnboardingStore: store };
});

import { OnboardingGuard } from "../onboarding-guard";

beforeEach(() => {
  mockReplace.mockClear();
  mockSetState.mockClear();
  mockProfileData = undefined;
  mockIsLoading = false;
  mockOnboardingComplete = false;
  mockPathname = "/home";
});

describe("OnboardingGuard", () => {
  it("shows spinner while profile is loading", () => {
    mockIsLoading = true;
    renderWithProviders(
      <OnboardingGuard><p>Dashboard</p></OnboardingGuard>
    );
    expect(screen.queryByText("Dashboard")).not.toBeInTheDocument();
  });

  it("renders children when profile exists", () => {
    mockProfileData = { user_id: "u-1", email: "test@example.com" };
    renderWithProviders(
      <OnboardingGuard><p>Dashboard</p></OnboardingGuard>
    );
    expect(screen.getByText("Dashboard")).toBeInTheDocument();
    expect(mockReplace).not.toHaveBeenCalled();
  });

  it("redirects to /onboarding when no profile and not complete", () => {
    mockProfileData = undefined;
    mockOnboardingComplete = false;
    renderWithProviders(
      <OnboardingGuard><p>Dashboard</p></OnboardingGuard>
    );
    expect(mockReplace).toHaveBeenCalledWith("/onboarding");
  });

  it("renders children when onboardingComplete is true", () => {
    mockOnboardingComplete = true;
    renderWithProviders(
      <OnboardingGuard><p>Dashboard</p></OnboardingGuard>
    );
    expect(screen.getByText("Dashboard")).toBeInTheDocument();
    expect(mockReplace).not.toHaveBeenCalled();
  });

  it("resyncs onboardingComplete when hasProfile is true but flag is false", () => {
    mockProfileData = { user_id: "u-1", email: "test@example.com" };
    mockOnboardingComplete = false;
    renderWithProviders(
      <OnboardingGuard><p>Dashboard</p></OnboardingGuard>
    );
    expect(screen.getByText("Dashboard")).toBeInTheDocument();
    expect(mockSetState).toHaveBeenCalledWith({ onboardingComplete: true });
  });

  it("does not resync when onboardingComplete is already true", () => {
    mockProfileData = { user_id: "u-1", email: "test@example.com" };
    mockOnboardingComplete = true;
    renderWithProviders(
      <OnboardingGuard><p>Dashboard</p></OnboardingGuard>
    );
    expect(screen.getByText("Dashboard")).toBeInTheDocument();
    expect(mockSetState).not.toHaveBeenCalled();
  });

  it("renders children when already on /onboarding path", () => {
    mockPathname = "/onboarding";
    mockProfileData = undefined;
    mockOnboardingComplete = false;
    renderWithProviders(
      <OnboardingGuard><p>Onboarding Content</p></OnboardingGuard>
    );
    expect(screen.getByText("Onboarding Content")).toBeInTheDocument();
    expect(mockReplace).not.toHaveBeenCalled();
  });
});
