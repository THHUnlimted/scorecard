import { describe, it, expect, beforeEach, beforeAll, vi } from "vitest";
import type { StoreApi, UseBoundStore } from "zustand";

// Mock localStorage before importing the store
const localStorageMock = (() => {
  let store: Record<string, string> = {};
  return {
    getItem: vi.fn((key: string) => store[key] ?? null),
    setItem: vi.fn((key: string, value: string) => { store[key] = value; }),
    removeItem: vi.fn((key: string) => { delete store[key]; }),
    clear: vi.fn(() => { store = {}; }),
    get length() { return Object.keys(store).length; },
    key: vi.fn((index: number) => Object.keys(store)[index] ?? null),
  };
})();

Object.defineProperty(globalThis, "localStorage", { value: localStorageMock, writable: true });

interface OnboardingAccount {
  id: string;
  creditor_name: string;
  account_type: string;
  current_balance: number | null;
  credit_limit: number | null;
  monthly_payment: number | null;
}

interface OnboardingStore {
  currentSlide: number;
  scoreSource: string | null;
  scoreValue: number | null;
  scoringModel: string | null;
  bureau: string | null;
  accounts: OnboardingAccount[];
  goalType: string | null;
  onboardingComplete: boolean;
  setSlide: (slide: number) => void;
  setScoreSource: (sourceId: string) => void;
  setScoreValue: (value: number | null) => void;
  setScoringModel: (model: string | null) => void;
  setBureau: (bureau: string | null) => void;
  addAccount: (account: OnboardingAccount) => void;
  removeAccount: (id: string) => void;
  setGoalType: (goal: string) => void;
  completeOnboarding: () => void;
  reset: () => void;
}

let useOnboardingStore: UseBoundStore<StoreApi<OnboardingStore>>;

beforeAll(async () => {
  const mod = await import("../use-onboarding-store");
  useOnboardingStore = mod.useOnboardingStore;
});

beforeEach(() => {
  useOnboardingStore.setState({
    currentSlide: 0,
    scoreSource: null,
    scoreValue: null,
    scoringModel: null,
    bureau: null,
    accounts: [],
    goalType: null,
    onboardingComplete: false,
  });
  localStorageMock.clear();
});

describe("useOnboardingStore", () => {
  it("starts with correct defaults", () => {
    const state = useOnboardingStore.getState();
    expect(state.currentSlide).toBe(0);
    expect(state.scoreSource).toBeNull();
    expect(state.scoreValue).toBeNull();
    expect(state.scoringModel).toBeNull();
    expect(state.bureau).toBeNull();
    expect(state.accounts).toEqual([]);
    expect(state.goalType).toBeNull();
    expect(state.onboardingComplete).toBe(false);
  });

  it("setScoreSource auto-populates model and bureau for locked sources", () => {
    useOnboardingStore.getState().setScoreSource("creditwise");
    const state = useOnboardingStore.getState();
    expect(state.scoreSource).toBe("creditwise");
    expect(state.scoringModel).toBe("vantage_3");
    expect(state.bureau).toBe("transunion");
  });

  it("setScoreSource sets null for unlocked fields", () => {
    useOnboardingStore.getState().setScoreSource("other");
    const state = useOnboardingStore.getState();
    expect(state.scoreSource).toBe("other");
    expect(state.scoringModel).toBeNull();
    expect(state.bureau).toBeNull();
  });

  it("addAccount and removeAccount manage the list", () => {
    const acct: OnboardingAccount = {
      id: "test-1",
      creditor_name: "Chase",
      account_type: "credit_card",
      current_balance: 1000,
      credit_limit: 5000,
      monthly_payment: null,
    };
    useOnboardingStore.getState().addAccount(acct);
    expect(useOnboardingStore.getState().accounts).toHaveLength(1);
    expect(useOnboardingStore.getState().accounts[0].creditor_name).toBe("Chase");

    useOnboardingStore.getState().removeAccount("test-1");
    expect(useOnboardingStore.getState().accounts).toHaveLength(0);
  });

  it("completeOnboarding sets flag and resets wizard state", () => {
    useOnboardingStore.getState().setScoreSource("creditwise");
    useOnboardingStore.getState().setScoreValue(750);
    useOnboardingStore.getState().setSlide(3);
    useOnboardingStore.getState().completeOnboarding();

    const state = useOnboardingStore.getState();
    expect(state.onboardingComplete).toBe(true);
    expect(state.currentSlide).toBe(0);
    expect(state.scoreSource).toBeNull();
    expect(state.scoreValue).toBeNull();
  });

  it("only persists onboardingComplete to localStorage", () => {
    useOnboardingStore.getState().setScoreValue(720);
    useOnboardingStore.getState().completeOnboarding();

    // Get the last value written to localStorage for this key
    const raw = localStorageMock.getItem("scorecard-onboarding");
    expect(raw).toBeTruthy();

    const parsed = JSON.parse(raw!);
    expect(parsed.state.onboardingComplete).toBe(true);
    // Wizard state should NOT be persisted (partialize strips it)
    expect(parsed.state.scoreValue).toBeUndefined();
    expect(parsed.state.currentSlide).toBeUndefined();
  });
});
