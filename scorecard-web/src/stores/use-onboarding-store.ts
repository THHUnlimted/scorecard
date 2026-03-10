import { create } from "zustand";
import { persist } from "zustand/middleware";
import { SCORE_SOURCES } from "@/lib/score-sources";

export interface OnboardingAccount {
  id: string;
  creditor_name: string;
  account_type: string;
  current_balance: number | null;
  credit_limit: number | null;
  monthly_payment: number | null;
}

interface OnboardingState {
  currentSlide: number;
  scoreSource: string | null;
  scoreValue: number | null;
  scoringModel: string | null;
  bureau: string | null;
  accounts: OnboardingAccount[];
  goalType: string | null;
  onboardingComplete: boolean;
}

interface OnboardingActions {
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

const initialState: OnboardingState = {
  currentSlide: 0,
  scoreSource: null,
  scoreValue: null,
  scoringModel: null,
  bureau: null,
  accounts: [],
  goalType: null,
  onboardingComplete: false,
};

export const useOnboardingStore = create<OnboardingState & OnboardingActions>()(
  persist(
    (set) => ({
      ...initialState,

      setSlide: (slide) => set({ currentSlide: slide }),

      setScoreSource: (sourceId) => {
        const source = SCORE_SOURCES.find((s) => s.id === sourceId);
        if (!source) return;
        set({
          scoreSource: sourceId,
          scoringModel: source.scoringModel,
          bureau: source.bureau,
        });
      },

      setScoreValue: (value) => set({ scoreValue: value }),
      setScoringModel: (model) => set({ scoringModel: model }),
      setBureau: (bureau) => set({ bureau }),

      addAccount: (account) =>
        set((state) => ({ accounts: [...state.accounts, account] })),

      removeAccount: (id) =>
        set((state) => ({
          accounts: state.accounts.filter((a) => a.id !== id),
        })),

      setGoalType: (goal) => set({ goalType: goal }),

      completeOnboarding: () =>
        set({
          ...initialState,
          onboardingComplete: true,
        }),

      reset: () => set(initialState),
    }),
    {
      name: "scorecard-onboarding",
      partialize: (state) => ({
        onboardingComplete: state.onboardingComplete,
      }),
    }
  )
);
