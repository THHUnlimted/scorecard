import { describe, it, expect, vi, beforeEach } from "vitest";
import { renderWithProviders, userEvent } from "@/test/test-utils";
import { screen, waitFor } from "@testing-library/react";

// ─── Mocks ───────────────────────────────────────────────────────

const mockPush = vi.fn();

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: mockPush, replace: vi.fn(), back: vi.fn(), prefetch: vi.fn() }),
  usePathname: () => "/onboarding",
  useSearchParams: () => new URLSearchParams(),
  useParams: () => ({}),
}));

vi.mock("sonner", () => ({
  toast: { success: vi.fn(), error: vi.fn() },
}));

const mockCreateProfileMutateAsync = vi.fn().mockResolvedValue({});
const mockCreateScoreMutateAsync = vi.fn().mockResolvedValue({});
const mockCreateAccountMutateAsync = vi.fn().mockResolvedValue({});

vi.mock("@/hooks/use-users", () => ({
  useCreateProfile: () => ({
    mutateAsync: mockCreateProfileMutateAsync,
    isPending: false,
  }),
  useUserProfile: () => ({ data: null, isLoading: false }),
}));

vi.mock("@/hooks/use-scores", () => ({
  useCreateScore: () => ({
    mutateAsync: mockCreateScoreMutateAsync,
    isPending: false,
  }),
}));

vi.mock("@/hooks/use-accounts", () => ({
  useCreateAccount: () => ({
    mutateAsync: mockCreateAccountMutateAsync,
    isPending: false,
  }),
}));

vi.mock("@/lib/api-client", () => ({
  api: {
    users: {
      getProfile: vi.fn().mockRejectedValue(new Error("Not found")),
    },
  },
}));

// ─── Mock onboarding store ──────────────────────────────────────

const {
  storeRef, mockSetSlide, mockSetScoreSource, mockSetScoreValue,
  mockSetScoringModel, mockSetBureau, mockAddAccount, mockRemoveAccount,
  mockSetGoalType, mockCompleteOnboarding,
} = vi.hoisted(() => {
  const storeRef = {
    current: {
      currentSlide: 0,
      scoreSource: null as string | null,
      scoreValue: null as number | null,
      scoringModel: null as string | null,
      bureau: null as string | null,
      accounts: [] as Array<{
        id: string; creditor_name: string; account_type: string;
        current_balance: number | null; credit_limit: number | null; monthly_payment: number | null;
      }>,
      goalType: null as string | null,
      onboardingComplete: false,
    },
  };
  const fn = vi.fn;
  return {
    storeRef,
    mockSetSlide: fn(),
    mockSetScoreSource: fn(),
    mockSetScoreValue: fn(),
    mockSetScoringModel: fn(),
    mockSetBureau: fn(),
    mockAddAccount: fn(),
    mockRemoveAccount: fn(),
    mockSetGoalType: fn(),
    mockCompleteOnboarding: fn(),
  };
});

vi.mock("@/stores/use-onboarding-store", () => {
  const actions = {
    setSlide: mockSetSlide,
    setScoreSource: mockSetScoreSource,
    setScoreValue: mockSetScoreValue,
    setScoringModel: mockSetScoringModel,
    setBureau: mockSetBureau,
    addAccount: mockAddAccount,
    removeAccount: mockRemoveAccount,
    setGoalType: mockSetGoalType,
    completeOnboarding: mockCompleteOnboarding,
    reset: vi.fn(),
  };
  const getAll = () => ({ ...storeRef.current, ...actions });
  const hook = Object.assign(
    (selector?: (s: ReturnType<typeof getAll>) => unknown) => {
      const full = getAll();
      return selector ? selector(full) : full;
    },
    {
      getState: () => getAll(),
      setState: (partial: Record<string, unknown>) => {
        Object.assign(storeRef.current, partial);
      },
    }
  );
  return { useOnboardingStore: hook };
});

import OnboardingPage from "../page";

beforeEach(() => {
  mockPush.mockClear();
  mockCreateProfileMutateAsync.mockClear().mockResolvedValue({});
  mockCreateScoreMutateAsync.mockClear().mockResolvedValue({});
  mockCreateAccountMutateAsync.mockClear().mockResolvedValue({});
  mockSetSlide.mockClear();
  mockSetScoreSource.mockClear();
  mockSetScoreValue.mockClear();
  mockSetGoalType.mockClear();
  mockAddAccount.mockClear();
  mockRemoveAccount.mockClear();
  mockCompleteOnboarding.mockClear();

  storeRef.current = {
    currentSlide: 0,
    scoreSource: null,
    scoreValue: null,
    scoringModel: null,
    bureau: null,
    accounts: [],
    goalType: null,
    onboardingComplete: false,
  };
});

describe("OnboardingPage", () => {
  it("renders welcome slide by default", () => {
    renderWithProviders(<OnboardingPage />);
    expect(screen.getByText("Scorecard")).toBeInTheDocument();
    expect(screen.getByText("Get Started")).toBeInTheDocument();
    expect(screen.getByText("I already have an account")).toBeInTheDocument();
  });

  it("Get Started calls setSlide(1)", async () => {
    const user = userEvent.setup();
    renderWithProviders(<OnboardingPage />);

    await user.click(screen.getByText("Get Started"));
    expect(mockSetSlide).toHaveBeenCalledWith(1);
  });

  it("source selection calls setScoreSource", async () => {
    const user = userEvent.setup();
    storeRef.current.currentSlide = 1;
    renderWithProviders(<OnboardingPage />);

    await user.click(screen.getByText("CreditWise"));
    expect(mockSetScoreSource).toHaveBeenCalledWith("creditwise");
  });

  it("model/bureau dropdowns disabled when source locks them", () => {
    storeRef.current = {
      ...storeRef.current,
      currentSlide: 1,
      scoreSource: "creditwise",
      scoringModel: "vantage_3",
      bureau: "transunion",
    };
    renderWithProviders(<OnboardingPage />);

    const modelSelect = screen.getByDisplayValue("VantageScore 3.0");
    expect(modelSelect).toBeDisabled();

    const bureauSelect = screen.getByDisplayValue("TransUnion");
    expect(bureauSelect).toBeDisabled();
  });

  it("continue disabled when score invalid", () => {
    storeRef.current = {
      ...storeRef.current,
      currentSlide: 1,
      scoreSource: "creditwise",
      scoreValue: 200,
      scoringModel: "vantage_3",
      bureau: "transunion",
    };
    renderWithProviders(<OnboardingPage />);

    const continueBtn = screen.getByText("Continue");
    expect(continueBtn).toBeDisabled();
  });

  it("continue enabled when score valid", async () => {
    const user = userEvent.setup();
    storeRef.current = {
      ...storeRef.current,
      currentSlide: 1,
      scoreSource: "creditwise",
      scoreValue: 720,
      scoringModel: "vantage_3",
      bureau: "transunion",
    };
    renderWithProviders(<OnboardingPage />);

    // Continue is disabled until a score is added to the list
    const continueBtn = screen.getByText("Continue");
    expect(continueBtn).toBeDisabled();

    // Click "+ Add Score" to add the score to the list
    await user.click(screen.getByText("+ Add Score"));

    // Now Continue should be enabled
    expect(continueBtn).not.toBeDisabled();
  });

  it("accounts slide shows added accounts with remove button", () => {
    storeRef.current = {
      ...storeRef.current,
      currentSlide: 2,
      accounts: [
        {
          id: "a-1",
          creditor_name: "Chase Sapphire",
          account_type: "credit_card",
          current_balance: 1000,
          credit_limit: 5000,
          monthly_payment: null,
        },
      ],
    };
    renderWithProviders(<OnboardingPage />);

    expect(screen.getByText("Chase Sapphire")).toBeInTheDocument();
    expect(screen.getByLabelText("Remove Chase Sapphire")).toBeInTheDocument();
  });

  it("skip for now calls setSlide(3)", async () => {
    const user = userEvent.setup();
    storeRef.current.currentSlide = 2;
    renderWithProviders(<OnboardingPage />);

    await user.click(screen.getByText("Skip for now"));
    expect(mockSetSlide).toHaveBeenCalledWith(3);
  });

  it("goal selection calls setGoalType", async () => {
    const user = userEvent.setup();
    storeRef.current.currentSlide = 3;
    renderWithProviders(<OnboardingPage />);

    await user.click(screen.getByText("Build My Score").closest("button")!);
    expect(mockSetGoalType).toHaveBeenCalledWith("general_improvement");
  });

  it("goal card highlighted when selected", () => {
    storeRef.current = {
      ...storeRef.current,
      currentSlide: 3,
      goalType: "general_improvement",
    };
    renderWithProviders(<OnboardingPage />);

    const goalBtn = screen.getByText("Build My Score").closest("button")!;
    expect(goalBtn.className).toContain("border-blue-500/60");
  });

  it("confirmation slide shows summary", async () => {
    const user = userEvent.setup();
    storeRef.current = {
      ...storeRef.current,
      currentSlide: 1,
      scoreSource: "creditwise",
      scoreValue: 720,
      scoringModel: "vantage_3",
      bureau: "transunion",
      goalType: "general_improvement",
      accounts: [
        {
          id: "a-1",
          creditor_name: "Chase",
          account_type: "credit_card",
          current_balance: 1000,
          credit_limit: 5000,
          monthly_payment: null,
        },
      ],
    };
    const { rerender } = renderWithProviders(<OnboardingPage />);

    // Add a score on slide 1
    await user.click(screen.getByText("+ Add Score"));

    // Navigate to confirmation slide (rerender preserves useState)
    storeRef.current.currentSlide = 4;
    rerender(<OnboardingPage />);

    expect(screen.getByText("All Set")).toBeInTheDocument();
    expect(screen.getByText(/1 manual/)).toBeInTheDocument();
    expect(screen.getByText("1 account")).toBeInTheDocument();
    expect(screen.getByText("Build My Score")).toBeInTheDocument();
    expect(screen.getByText("Go to Dashboard")).toBeInTheDocument();
  });

  it("Go to Dashboard calls API endpoints in order", async () => {
    const user = userEvent.setup();
    storeRef.current = {
      ...storeRef.current,
      currentSlide: 1,
      scoreSource: "creditwise",
      scoreValue: 720,
      scoringModel: "vantage_3",
      bureau: "transunion",
      goalType: "general_improvement",
      accounts: [
        {
          id: "a-1",
          creditor_name: "Chase",
          account_type: "credit_card",
          current_balance: 1000,
          credit_limit: 5000,
          monthly_payment: null,
        },
      ],
    };
    const { rerender } = renderWithProviders(<OnboardingPage />);

    // Add a score on slide 1
    await user.click(screen.getByText("+ Add Score"));

    // Navigate to confirmation slide
    storeRef.current.currentSlide = 4;
    rerender(<OnboardingPage />);

    await user.click(screen.getByText("Go to Dashboard"));

    await waitFor(() => {
      expect(mockCreateProfileMutateAsync).toHaveBeenCalledWith({
        preferences: { goal_type: "general_improvement" },
      });
    });

    expect(mockCreateScoreMutateAsync).toHaveBeenCalledWith({
      score_value: 720,
      scoring_model: "vantage_3",
      bureau: "transunion",
      source: "manual_entry",
    });

    expect(mockCreateAccountMutateAsync).toHaveBeenCalledWith({
      creditor_name: "Chase",
      account_type: "credit_card",
      current_balance: 1000,
      credit_limit: 5000,
      monthly_payment: null,
    });

    await waitFor(() => {
      expect(mockPush).toHaveBeenCalledWith("/credit-builder/diagnostic");
    });
  });
});
