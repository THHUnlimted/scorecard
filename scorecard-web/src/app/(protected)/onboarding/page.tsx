"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { useOnboardingStore, type OnboardingAccount } from "@/stores/use-onboarding-store";
import { useCreateProfile } from "@/hooks/use-users";
import { useCreateScore } from "@/hooks/use-scores";
import { useCreateAccount } from "@/hooks/use-accounts";
import {
  SCORE_SOURCES,
  SCORING_MODELS,
  BUREAUS,
  GOAL_TYPES,
  ACCOUNT_TYPES,
} from "@/lib/score-sources";
import { api } from "@/lib/api-client";

// ─── Ambient orb keyframes (injected via style tag) ──────────────
const ambientStyles = `
@keyframes drift1 { 0%,100% { transform: translate(0,0); } 50% { transform: translate(30px,-20px); } }
@keyframes drift2 { 0%,100% { transform: translate(0,0); } 50% { transform: translate(-20px,30px); } }
@keyframes drift3 { 0%,100% { transform: translate(0,0); } 50% { transform: translate(15px,25px); } }
`;

// ─── Sub-components ──────────────────────────────────────────────

function ProgressBar({ step }: { step: number }) {
  return (
    <div className="mb-8 flex gap-2">
      {[1, 2, 3].map((i) => (
        <div
          key={i}
          className={`h-1 flex-1 rounded-full transition-colors duration-300 ${
            i < step ? "bg-blue-500" : i === step ? "bg-blue-400" : "bg-white/20"
          }`}
        />
      ))}
    </div>
  );
}

function GoalIcon({ icon }: { icon: string }) {
  if (icon === "home") {
    return (
      <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M2.25 12l8.954-8.955a1.126 1.126 0 011.591 0L21.75 12M4.5 9.75v10.125c0 .621.504 1.125 1.125 1.125H9.75v-4.875c0-.621.504-1.125 1.125-1.125h2.25c.621 0 1.125.504 1.125 1.125V21h4.125c.621 0 1.125-.504 1.125-1.125V9.75M8.25 21h8.25" />
      </svg>
    );
  }
  if (icon === "trending-up") {
    return (
      <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M2.25 18L9 11.25l4.306 4.307a11.95 11.95 0 015.814-5.519l2.74-1.22m0 0l-5.94-2.28m5.94 2.28l-2.28 5.941" />
      </svg>
    );
  }
  // credit-card
  return (
    <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M2.25 8.25h19.5M2.25 9h19.5m-16.5 5.25h6m-6 2.25h3m-3.75 3h15a2.25 2.25 0 002.25-2.25V6.75A2.25 2.25 0 0019.5 4.5h-15a2.25 2.25 0 00-2.25 2.25v10.5A2.25 2.25 0 004.5 19.5z" />
    </svg>
  );
}

// ─── Input styling constants ─────────────────────────────────────

const frostedInput =
  "w-full rounded-xl border border-white/[0.15] bg-white/[0.08] px-4 py-3 text-white backdrop-blur-sm placeholder:text-white/40 focus:border-blue-500/60 focus:outline-none focus:ring-1 focus:ring-blue-500/40";

const frostedSelect =
  "w-full appearance-none rounded-xl border border-white/[0.15] bg-white/[0.08] px-4 py-3 text-white backdrop-blur-sm focus:border-blue-500/60 focus:outline-none focus:ring-1 focus:ring-blue-500/40";

// ─── Main page ───────────────────────────────────────────────────

export default function OnboardingPage() {
  const router = useRouter();
  const currentSlide = useOnboardingStore((s) => s.currentSlide);
  const scoreSource = useOnboardingStore((s) => s.scoreSource);
  const scoreValue = useOnboardingStore((s) => s.scoreValue);
  const scoringModel = useOnboardingStore((s) => s.scoringModel);
  const bureau = useOnboardingStore((s) => s.bureau);
  const accounts = useOnboardingStore((s) => s.accounts);
  const goalType = useOnboardingStore((s) => s.goalType);
  const {
    setSlide, setScoreSource, setScoreValue, setScoringModel,
    setBureau, addAccount, removeAccount, setGoalType, completeOnboarding,
  } = useOnboardingStore.getState();
  const createProfile = useCreateProfile();
  const createScore = useCreateScore();
  const createAccount = useCreateAccount();

  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isCheckingProfile, setIsCheckingProfile] = useState(false);

  // Account form state
  const [showAccountForm, setShowAccountForm] = useState(false);
  const [accountName, setAccountName] = useState("");
  const [accountType, setAccountType] = useState("credit_card");
  const [accountBalance, setAccountBalance] = useState("");
  const [accountCreditLimit, setAccountCreditLimit] = useState("");
  const [accountMonthlyPayment, setAccountMonthlyPayment] = useState("");

  const isLoanType = ["auto_loan", "mortgage", "student_loan", "personal_loan", "home_equity"].includes(accountType);

  const resetAccountForm = () => {
    setAccountName("");
    setAccountType("credit_card");
    setAccountBalance("");
    setAccountCreditLimit("");
    setAccountMonthlyPayment("");
    setShowAccountForm(false);
  };

  const handleAddAccount = () => {
    if (!accountName.trim()) return;
    const account: OnboardingAccount = {
      id: crypto.randomUUID(),
      creditor_name: accountName.trim(),
      account_type: accountType,
      current_balance: accountBalance ? Number(accountBalance) : null,
      credit_limit: accountType === "credit_card" && accountCreditLimit ? Number(accountCreditLimit) : null,
      monthly_payment: isLoanType && accountMonthlyPayment ? Number(accountMonthlyPayment) : null,
    };
    addAccount(account);
    resetAccountForm();
  };

  const scoreValid =
    scoreSource &&
    scoreValue !== null &&
    scoreValue >= 300 &&
    scoreValue <= 850 &&
    scoringModel &&
    bureau;

  const handleExistingAccount = async () => {
    setIsCheckingProfile(true);
    try {
      const profile = await api.users.getProfile();
      if (profile) {
        completeOnboarding();
        router.push("/credit-builder/diagnostic");
      }
    } catch {
      // No profile — stay on welcome
    } finally {
      setIsCheckingProfile(false);
    }
  };

  const handleSubmit = async () => {
    if (!scoringModel || !bureau || scoreValue === null) return;
    setIsSubmitting(true);
    try {
      await createProfile.mutateAsync({
        preferences: { goal_type: goalType },
      });

      await createScore.mutateAsync({
        score_value: scoreValue,
        scoring_model: scoringModel,
        bureau: bureau,
        source: "manual_entry",
      });

      await Promise.all(
        accounts.map((acct) =>
          createAccount.mutateAsync({
            creditor_name: acct.creditor_name,
            account_type: acct.account_type,
            current_balance: acct.current_balance,
            credit_limit: acct.credit_limit,
            monthly_payment: acct.monthly_payment,
          })
        )
      );

      completeOnboarding();
      router.push("/credit-builder/diagnostic");
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Something went wrong";
      toast.error(msg);
    } finally {
      setIsSubmitting(false);
    }
  };

  const selectedSource = SCORE_SOURCES.find((s) => s.id === scoreSource);
  const modelLocked = selectedSource?.scoringModel != null;
  const bureauLocked = selectedSource?.bureau != null;

  const goalLabel = GOAL_TYPES.find((g) => g.value === goalType)?.label;
  const modelLabel = SCORING_MODELS.find((m) => m.value === scoringModel)?.label;

  return (
    <>
      <style>{ambientStyles}</style>
      <div className="relative flex min-h-screen items-center justify-center overflow-hidden bg-[#04040E]">
        {/* Ambient orbs */}
        <div
          className="pointer-events-none absolute left-[-10%] top-[10%] h-[400px] w-[400px] rounded-full bg-blue-600/20 blur-[80px]"
          style={{ animation: "drift1 12s ease-in-out infinite" }}
        />
        <div
          className="pointer-events-none absolute bottom-[5%] right-[-5%] h-[350px] w-[350px] rounded-full bg-purple-600/15 blur-[80px]"
          style={{ animation: "drift2 15s ease-in-out infinite" }}
        />
        <div
          className="pointer-events-none absolute left-[40%] top-[60%] h-[300px] w-[300px] rounded-full bg-cyan-500/10 blur-[80px]"
          style={{ animation: "drift3 18s ease-in-out infinite" }}
        />

        {/* Slide container */}
        <div className="relative w-full max-w-[400px] px-6">
          {/* ─── Slide 0: Welcome ─── */}
          {currentSlide === 0 && (
            <div className="flex flex-col items-center text-center">
              {/* Score preview ring */}
              <div className="relative mb-8 flex h-32 w-32 items-center justify-center rounded-full bg-gradient-to-br from-blue-500/30 to-purple-500/20 shadow-lg shadow-blue-500/10">
                <span className="font-display text-4xl font-bold text-white">760</span>
              </div>

              <h1 className="font-display text-3xl font-bold text-white">Scorecard</h1>
              <p className="mt-2 text-sm text-white/60">Credit Intelligence</p>

              <button
                onClick={() => setSlide(1)}
                className="mt-10 w-full rounded-xl bg-blue-600 py-3.5 text-sm font-semibold text-white transition-colors hover:bg-blue-500"
              >
                Get Started
              </button>

              <button
                onClick={handleExistingAccount}
                disabled={isCheckingProfile}
                className="mt-3 text-sm text-white/50 transition-colors hover:text-white/80 disabled:opacity-50"
              >
                {isCheckingProfile ? "Checking..." : "I already have an account"}
              </button>
            </div>
          )}

          {/* ─── Slide 1: Score ─── */}
          {currentSlide === 1 && (
            <div>
              <ProgressBar step={1} />
              <h2 className="font-display text-2xl font-bold text-white">Your Credit Score</h2>
              <p className="mt-1 text-sm text-white/50">Where did you check your score?</p>

              {/* Source grid */}
              <div className="mt-6 grid grid-cols-2 gap-3">
                {SCORE_SOURCES.map((source) => (
                  <button
                    key={source.id}
                    onClick={() => setScoreSource(source.id)}
                    className={`rounded-xl border p-3 text-left transition-colors ${
                      scoreSource === source.id
                        ? "border-blue-500/60 bg-blue-600/15"
                        : "border-white/[0.15] bg-white/[0.05] hover:bg-white/[0.08]"
                    }`}
                  >
                    <p className="text-sm font-medium text-white">{source.label}</p>
                    <p className="mt-0.5 text-xs text-white/40">{source.description}</p>
                  </button>
                ))}
              </div>

              {/* Score input */}
              <div className="mt-6">
                <label className="mb-1.5 block text-xs text-white/50">Score</label>
                <input
                  type="number"
                  min={300}
                  max={850}
                  placeholder="300 – 850"
                  value={scoreValue ?? ""}
                  onChange={(e) => {
                    const v = e.target.value === "" ? null : Number(e.target.value);
                    setScoreValue(v);
                  }}
                  className={frostedInput}
                />
              </div>

              {/* Model dropdown */}
              <div className="mt-4">
                <label className="mb-1.5 block text-xs text-white/50">Scoring Model</label>
                <select
                  value={scoringModel ?? ""}
                  onChange={(e) => setScoringModel(e.target.value || null)}
                  disabled={modelLocked}
                  className={`${frostedSelect} ${modelLocked ? "opacity-60" : ""}`}
                >
                  <option value="" className="bg-gray-900">Select model</option>
                  {SCORING_MODELS.map((m) => (
                    <option key={m.value} value={m.value} className="bg-gray-900">{m.label}</option>
                  ))}
                </select>
              </div>

              {/* Bureau dropdown */}
              <div className="mt-4">
                <label className="mb-1.5 block text-xs text-white/50">Bureau</label>
                <select
                  value={bureau ?? ""}
                  onChange={(e) => setBureau(e.target.value || null)}
                  disabled={bureauLocked}
                  className={`${frostedSelect} ${bureauLocked ? "opacity-60" : ""}`}
                >
                  <option value="" className="bg-gray-900">Select bureau</option>
                  {BUREAUS.map((b) => (
                    <option key={b.value} value={b.value} className="bg-gray-900">{b.label}</option>
                  ))}
                </select>
              </div>

              <a
                href="/scores/sources"
                target="_blank"
                rel="noopener noreferrer"
                className="mt-4 block text-center text-xs text-white/50 underline transition-colors hover:text-white/70"
              >
                Where do I find my score?
              </a>

              <button
                onClick={() => setSlide(2)}
                disabled={!scoreValid}
                className="mt-4 w-full rounded-xl bg-blue-600 py-3.5 text-sm font-semibold text-white transition-colors hover:bg-blue-500 disabled:opacity-40 disabled:hover:bg-blue-600"
              >
                Continue
              </button>
            </div>
          )}

          {/* ─── Slide 2: Accounts ─── */}
          {currentSlide === 2 && (
            <div>
              <ProgressBar step={2} />
              <h2 className="font-display text-2xl font-bold text-white">Your Accounts</h2>
              <p className="mt-1 text-sm text-white/50">Add your credit accounts for better analysis.</p>

              {/* Account cards */}
              {accounts.length > 0 && (
                <div className="mt-4 space-y-2">
                  {accounts.map((acct) => (
                    <div
                      key={acct.id}
                      className="flex items-center justify-between rounded-xl border border-white/[0.15] bg-white/[0.05] p-3"
                    >
                      <div>
                        <p className="text-sm font-medium text-white">{acct.creditor_name}</p>
                        <p className="text-xs text-white/40">
                          {ACCOUNT_TYPES.find((t) => t.value === acct.account_type)?.label}
                          {acct.current_balance !== null && ` · $${acct.current_balance.toLocaleString()}`}
                        </p>
                      </div>
                      <button
                        onClick={() => removeAccount(acct.id)}
                        className="text-white/40 transition-colors hover:text-red-400"
                        aria-label={`Remove ${acct.creditor_name}`}
                      >
                        &times;
                      </button>
                    </div>
                  ))}
                </div>
              )}

              {/* Add account form */}
              {showAccountForm ? (
                <div className="mt-4 space-y-3 rounded-xl border border-white/[0.15] bg-white/[0.05] p-4">
                  <input
                    placeholder="Creditor name"
                    value={accountName}
                    onChange={(e) => setAccountName(e.target.value)}
                    className={frostedInput}
                  />
                  <select
                    value={accountType}
                    onChange={(e) => setAccountType(e.target.value)}
                    className={frostedSelect}
                  >
                    {ACCOUNT_TYPES.map((t) => (
                      <option key={t.value} value={t.value} className="bg-gray-900">{t.label}</option>
                    ))}
                  </select>
                  <input
                    type="number"
                    placeholder="Current balance"
                    value={accountBalance}
                    onChange={(e) => setAccountBalance(e.target.value)}
                    className={frostedInput}
                  />
                  {accountType === "credit_card" && (
                    <input
                      type="number"
                      placeholder="Credit limit"
                      value={accountCreditLimit}
                      onChange={(e) => setAccountCreditLimit(e.target.value)}
                      className={frostedInput}
                    />
                  )}
                  {isLoanType && (
                    <input
                      type="number"
                      placeholder="Monthly payment"
                      value={accountMonthlyPayment}
                      onChange={(e) => setAccountMonthlyPayment(e.target.value)}
                      className={frostedInput}
                    />
                  )}
                  <div className="flex gap-2">
                    <button
                      onClick={handleAddAccount}
                      disabled={!accountName.trim()}
                      className="flex-1 rounded-xl bg-blue-600 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-blue-500 disabled:opacity-40"
                    >
                      Add
                    </button>
                    <button
                      onClick={resetAccountForm}
                      className="flex-1 rounded-xl border border-white/[0.15] py-2.5 text-sm text-white/60 transition-colors hover:bg-white/[0.05]"
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              ) : (
                <button
                  onClick={() => setShowAccountForm(true)}
                  className="mt-4 w-full rounded-xl border border-dashed border-white/20 py-3 text-sm text-white/50 transition-colors hover:border-white/40 hover:text-white/70"
                >
                  + Add an account
                </button>
              )}

              <div className="mt-8 flex gap-3">
                <button
                  onClick={() => setSlide(3)}
                  className="flex-1 rounded-xl border border-white/[0.15] py-3.5 text-sm text-white/60 transition-colors hover:bg-white/[0.05]"
                >
                  Skip for now
                </button>
                <button
                  onClick={() => setSlide(3)}
                  className="flex-1 rounded-xl bg-blue-600 py-3.5 text-sm font-semibold text-white transition-colors hover:bg-blue-500"
                >
                  Continue
                </button>
              </div>
            </div>
          )}

          {/* ─── Slide 3: Goal ─── */}
          {currentSlide === 3 && (
            <div>
              <ProgressBar step={3} />
              <h2 className="font-display text-2xl font-bold text-white">Your Goal</h2>
              <p className="mt-1 text-sm text-white/50">What are you working toward?</p>

              <div className="mt-6 space-y-3">
                {GOAL_TYPES.map((goal) => (
                  <button
                    key={goal.value}
                    onClick={() => setGoalType(goal.value)}
                    className={`flex w-full items-center gap-4 rounded-xl border p-4 text-left transition-colors ${
                      goalType === goal.value
                        ? "border-blue-500/60 bg-blue-600/15"
                        : "border-white/[0.15] bg-white/[0.05] hover:bg-white/[0.08]"
                    }`}
                  >
                    <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-white/10 text-white/70">
                      <GoalIcon icon={goal.icon} />
                    </div>
                    <div>
                      <p className="text-sm font-medium text-white">{goal.label}</p>
                      <p className="mt-0.5 text-xs text-white/40">{goal.description}</p>
                    </div>
                  </button>
                ))}
              </div>

              <button
                onClick={() => setSlide(4)}
                disabled={!goalType}
                className="mt-8 w-full rounded-xl bg-blue-600 py-3.5 text-sm font-semibold text-white transition-colors hover:bg-blue-500 disabled:opacity-40 disabled:hover:bg-blue-600"
              >
                Continue
              </button>
            </div>
          )}

          {/* ─── Slide 4: Confirmation ─── */}
          {currentSlide === 4 && (
            <div className="text-center">
              <div className="mx-auto mb-6 flex h-16 w-16 items-center justify-center rounded-full bg-gradient-to-br from-blue-500/30 to-green-500/20">
                <svg className="h-8 w-8 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M4.5 12.75l6 6 9-13.5" />
                </svg>
              </div>

              <h2 className="font-display text-2xl font-bold text-white">All Set</h2>
              <p className="mt-2 text-sm text-white/50">
                Here&apos;s what we&apos;ll start with:
              </p>

              <div className="mt-6 space-y-2 text-left">
                <div className="rounded-xl border border-white/[0.15] bg-white/[0.05] px-4 py-3">
                  <p className="text-xs text-white/40">Score</p>
                  <p className="text-sm font-medium text-white">
                    {scoreValue} · {modelLabel}
                  </p>
                </div>
                {accounts.length > 0 && (
                  <div className="rounded-xl border border-white/[0.15] bg-white/[0.05] px-4 py-3">
                    <p className="text-xs text-white/40">Accounts</p>
                    <p className="text-sm font-medium text-white">
                      {accounts.length} account{accounts.length !== 1 ? "s" : ""}
                    </p>
                  </div>
                )}
                <div className="rounded-xl border border-white/[0.15] bg-white/[0.05] px-4 py-3">
                  <p className="text-xs text-white/40">Goal</p>
                  <p className="text-sm font-medium text-white">{goalLabel}</p>
                </div>
              </div>

              <button
                onClick={handleSubmit}
                disabled={isSubmitting}
                className="mt-8 w-full rounded-xl bg-blue-600 py-3.5 text-sm font-semibold text-white transition-colors hover:bg-blue-500 disabled:opacity-60"
              >
                {isSubmitting ? (
                  <span className="flex items-center justify-center gap-2">
                    <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/30 border-t-white" />
                    Setting up...
                  </span>
                ) : (
                  "Go to Dashboard"
                )}
              </button>
            </div>
          )}
        </div>
      </div>
    </>
  );
}
