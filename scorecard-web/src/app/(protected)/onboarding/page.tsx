"use client";

import { useState, useEffect, useRef, useCallback } from "react";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { useOnboardingStore, type OnboardingAccount } from "@/stores/use-onboarding-store";
import { useCreateProfile } from "@/hooks/use-users";
import { useCreateScore } from "@/hooks/use-scores";
import { useCreateAccount } from "@/hooks/use-accounts";
import { useUploadReport } from "@/hooks/use-report-import";
import type { ReportImportResponse } from "@/lib/api-client";
import {
  SCORE_SOURCES,
  SCORING_MODELS,
  BUREAUS,
  GOAL_TYPES,
  ACCOUNT_TYPES,
} from "@/lib/score-sources";
import { api } from "@/lib/api-client";

interface ManualScore {
  id: string;
  score_value: number;
  scoring_model: string;
  bureau: string;
  source: string;
}

// ─── Ambient orb + welcome animation keyframes ──────────────────
const ambientStyles = `
@keyframes drift1 { 0%,100% { transform: translate(0,0); } 50% { transform: translate(30px,-20px); } }
@keyframes drift2 { 0%,100% { transform: translate(0,0); } 50% { transform: translate(-20px,30px); } }
@keyframes drift3 { 0%,100% { transform: translate(0,0); } 50% { transform: translate(15px,25px); } }
@keyframes shimmer {
  0% { background-position: -200% center; }
  100% { background-position: 200% center; }
}
@keyframes pulse-glow {
  0%, 100% { box-shadow: 0 0 20px rgba(59,130,246,0.4), 0 0 60px rgba(59,130,246,0.1); }
  50% { box-shadow: 0 0 30px rgba(59,130,246,0.6), 0 0 80px rgba(59,130,246,0.2); }
}
@keyframes ring-rotate {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}
@keyframes fade-up {
  0% { opacity: 0; transform: translateY(20px); }
  100% { opacity: 1; transform: translateY(0); }
}
`;

// ─── Animated score counter hook ─────────────────────────────────

function useAnimatedScore() {
  const [score, setScore] = useState(760);
  const frameRef = useRef<number>();
  const targetRef = useRef(760);
  const currentRef = useRef(760);

  const pickNewTarget = useCallback(() => {
    const targets = [680, 695, 710, 725, 740, 755, 760, 770, 785, 800, 812];
    let next: number;
    do {
      next = targets[Math.floor(Math.random() * targets.length)];
    } while (next === targetRef.current);
    targetRef.current = next;
  }, []);

  useEffect(() => {
    let elapsed = 0;
    let lastTime = performance.now();
    const HOLD_MS = 3500;

    const tick = (now: number) => {
      const dt = now - lastTime;
      lastTime = now;
      elapsed += dt;

      const diff = targetRef.current - currentRef.current;
      if (Math.abs(diff) > 0.3) {
        currentRef.current += diff * 0.02;
        const rounded = Math.round(currentRef.current);
        setScore((prev) => (prev === rounded ? prev : rounded));
      } else if (currentRef.current !== targetRef.current) {
        currentRef.current = targetRef.current;
        setScore(targetRef.current);
      }

      if (elapsed > HOLD_MS && currentRef.current === targetRef.current) {
        elapsed = 0;
        pickNewTarget();
      }

      frameRef.current = requestAnimationFrame(tick);
    };

    frameRef.current = requestAnimationFrame(tick);
    return () => {
      if (frameRef.current) cancelAnimationFrame(frameRef.current);
    };
  }, [pickNewTarget]);

  return score;
}

// ─── Welcome slide component ────────────────────────────────────

function WelcomeSlide({
  onGetStarted,
  onExistingAccount,
  isCheckingProfile,
}: {
  onGetStarted: () => void;
  onExistingAccount: () => void;
  isCheckingProfile: boolean;
}) {
  const animatedScore = useAnimatedScore();

  const scoreRatio = (animatedScore - 300) / 550;
  const ringGradient =
    scoreRatio > 0.7
      ? "from-emerald-400 via-blue-400 to-cyan-400"
      : scoreRatio > 0.5
        ? "from-blue-400 via-indigo-400 to-purple-400"
        : "from-amber-400 via-orange-400 to-red-400";

  return (
    <div className="flex flex-col items-center text-center">
      {/* Animated score ring */}
      <div
        className="relative mb-10 flex h-40 w-40 items-center justify-center"
        style={{ animation: "fade-up 0.8s ease-out both" }}
      >
        <div
          className={`absolute inset-0 rounded-full bg-gradient-to-r ${ringGradient} opacity-60 blur-sm`}
          style={{ animation: "ring-rotate 8s linear infinite" }}
        />
        <div className="absolute inset-[3px] rounded-full bg-[#04040E]" />
        <span
          className="relative font-display text-5xl font-bold tabular-nums"
          style={{
            background: `linear-gradient(135deg, #fff 30%, rgba(147,197,253,0.9) 100%)`,
            WebkitBackgroundClip: "text",
            WebkitTextFillColor: "transparent",
          }}
        >
          {animatedScore}
        </span>
      </div>

      <h1
        className="font-display text-4xl font-bold text-white"
        style={{ animation: "fade-up 0.8s ease-out 0.2s both" }}
      >
        Scorecard
      </h1>

      <p
        className="mt-3 text-sm tracking-wide"
        style={{ animation: "fade-up 0.8s ease-out 0.4s both" }}
      >
        <span className="text-white/60">Credit </span>
        <span
          className="font-semibold"
          style={{
            background: "linear-gradient(90deg, rgba(147,197,253,0.8) 0%, #fff 25%, rgba(147,197,253,0.8) 50%, #fff 75%, rgba(147,197,253,0.8) 100%)",
            backgroundSize: "200% auto",
            WebkitBackgroundClip: "text",
            WebkitTextFillColor: "transparent",
            animation: "shimmer 3s linear infinite",
          }}
        >
          Intelligence
        </span>
      </p>

      <button
        onClick={onGetStarted}
        className="mt-12 w-full rounded-xl bg-gradient-to-r from-blue-600 to-blue-500 py-4 text-sm font-semibold text-white transition-all hover:from-blue-500 hover:to-blue-400 active:scale-[0.98]"
        style={{
          animation: "fade-up 0.8s ease-out 0.6s both, pulse-glow 3s ease-in-out 1.4s infinite",
        }}
      >
        Get Started
      </button>

      <button
        onClick={onExistingAccount}
        disabled={isCheckingProfile}
        className="mt-4 text-sm text-white/40 transition-colors hover:text-white/70 disabled:opacity-50"
        style={{ animation: "fade-up 0.8s ease-out 0.8s both" }}
      >
        {isCheckingProfile ? "Checking..." : "I already have an account"}
      </button>
    </div>
  );
}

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
    setBureau, addAccount, removeAccount, toggleGoal, completeOnboarding,
  } = useOnboardingStore.getState();
  const createProfile = useCreateProfile();
  const createScore = useCreateScore();
  const createAccount = useCreateAccount();

  const uploadReport = useUploadReport();
  const reportInputRef = useRef<HTMLInputElement>(null);
  const [reportResults, setReportResults] = useState<ReportImportResponse[]>([]);
  const [uploadError, setUploadError] = useState<string | null>(null);

  const [addedScores, setAddedScores] = useState<ManualScore[]>([]);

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

  const handleReportFile = (file: File) => {
    setUploadError(null);
    if (file.type !== "application/pdf") {
      setUploadError("Only PDF files are accepted");
      return;
    }
    if (file.size > 20 * 1024 * 1024) {
      setUploadError("File too large (max 20MB)");
      return;
    }
    uploadReport.mutate(file, {
      onSuccess: (data) => {
        setReportResults((prev) => [...prev, data]);
      },
    });
  };

  const handleAddManualScore = () => {
    if (!scoreValid || scoreValue === null || !scoringModel || !bureau) return;
    setAddedScores((prev) => [
      ...prev,
      { id: crypto.randomUUID(), score_value: scoreValue, scoring_model: scoringModel, bureau, source: "manual_entry" },
    ]);
    // Reset form for next entry
    useOnboardingStore.setState({ scoreValue: null, scoreSource: null, scoringModel: null, bureau: null });
  };

  const removeManualScore = (id: string) => {
    setAddedScores((prev) => prev.filter((s) => s.id !== id));
  };

  const scoreValid =
    scoreSource &&
    scoreValue !== null &&
    scoreValue >= 300 &&
    scoreValue <= 850 &&
    scoringModel &&
    bureau;

  // Allow continuing if at least one score was added or one report uploaded
  const canContinueFromScore = addedScores.length > 0 || reportResults.length > 0;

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
    if (addedScores.length === 0 && reportResults.length === 0) return;
    setIsSubmitting(true);
    try {
      await createProfile.mutateAsync({
        preferences: { goal_type: goalType[0] ?? null },
      });

      // Scores and accounts can run in parallel — both depend on profile, not each other
      await Promise.all([
        ...addedScores.map((s) =>
          createScore.mutateAsync({
            score_value: s.score_value,
            scoring_model: s.scoring_model,
            bureau: s.bureau,
            source: s.source,
          })
        ),
        ...accounts.map((acct) =>
          createAccount.mutateAsync({
            creditor_name: acct.creditor_name,
            account_type: acct.account_type,
            current_balance: acct.current_balance,
            credit_limit: acct.credit_limit,
            monthly_payment: acct.monthly_payment,
          })
        ),
      ]);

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

  const goalLabels = GOAL_TYPES.filter((g) => goalType.includes(g.value)).map((g) => g.label);

  return (
    <>
      <style>{ambientStyles}</style>
      <div className="relative flex min-h-screen items-center justify-center overflow-x-hidden bg-[#04040E] py-12">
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
            <WelcomeSlide
              onGetStarted={() => setSlide(1)}
              onExistingAccount={handleExistingAccount}
              isCheckingProfile={isCheckingProfile}
            />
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

              {/* Add Score button */}
              <button
                onClick={handleAddManualScore}
                disabled={!scoreValid}
                className="mt-4 w-full rounded-xl bg-blue-600/80 py-3 text-sm font-semibold text-white transition-colors hover:bg-blue-500 disabled:opacity-40 disabled:hover:bg-blue-600/80"
              >
                + Add Score
              </button>

              {/* Added scores list */}
              {addedScores.length > 0 && (
                <div className="mt-3 space-y-2">
                  {addedScores.map((s) => (
                    <div key={s.id} className="flex items-center justify-between rounded-xl border border-blue-500/30 bg-blue-500/10 px-3 py-2">
                      <div>
                        <p className="text-sm font-medium text-white">{s.score_value}</p>
                        <p className="text-xs text-white/40">
                          {SCORING_MODELS.find((m) => m.value === s.scoring_model)?.label} · {BUREAUS.find((b) => b.value === s.bureau)?.label}
                        </p>
                      </div>
                      <button onClick={() => removeManualScore(s.id)} className="text-white/40 hover:text-red-400">&times;</button>
                    </div>
                  ))}
                </div>
              )}

              {/* Tip + helper link */}
              <div className="mt-5 rounded-xl border border-blue-500/10 bg-blue-500/[0.04] px-4 py-3">
                <p className="text-xs leading-relaxed text-white/50">
                  <span className="font-medium text-blue-400/80">Tip:</span>{" "}
                  Card recommendations require at least 1 FICO® 8 score. Most banks and credit unions provide this free.
                </p>
                <a
                  href="https://www.myfico.com/free-credit-score"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="mt-1.5 inline-block text-xs text-blue-400/70 underline underline-offset-2 transition-colors hover:text-blue-300"
                >
                  Don&apos;t have one? Check yours free &rarr;
                </a>
              </div>

              {/* ── Or upload credit report ── */}
              <div className="mt-6 flex items-center gap-3">
                <div className="h-px flex-1 bg-white/15" />
                <span className="text-xs text-white/40">or</span>
                <div className="h-px flex-1 bg-white/15" />
              </div>

              <div className="mt-4">
                <input
                  ref={reportInputRef}
                  type="file"
                  accept=".pdf,application/pdf"
                  onChange={(e) => {
                    const file = e.target.files?.[0];
                    if (file) handleReportFile(file);
                    if (reportInputRef.current) reportInputRef.current.value = "";
                  }}
                  className="hidden"
                />

                {/* Uploaded report results */}
                {reportResults.length > 0 && (
                  <div className="space-y-2 mb-3">
                    {reportResults.map((r, i) => (
                      <div key={i} className="rounded-xl border border-green-500/30 bg-green-500/10 p-3">
                        <div className="flex items-center gap-2">
                          <svg className="h-4 w-4 text-green-400 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                            <path strokeLinecap="round" strokeLinejoin="round" d="M9 12.75 11.25 15 15 9.75M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z" />
                          </svg>
                          <p className="text-xs font-medium text-green-300">
                            {r.bureau ? `${r.bureau.charAt(0).toUpperCase() + r.bureau.slice(1)}` : "Report"} — {r.scores_created} score{r.scores_created !== 1 ? "s" : ""}, {r.accounts_created} account{r.accounts_created !== 1 ? "s" : ""}
                          </p>
                        </div>
                      </div>
                    ))}
                  </div>
                )}

                {/* Upload button (always shown for adding more) */}
                <button
                  onClick={() => reportInputRef.current?.click()}
                  disabled={uploadReport.isPending}
                  className="w-full rounded-xl border border-dashed border-white/20 py-4 text-center transition-colors hover:border-white/40 hover:bg-white/[0.03] disabled:opacity-60"
                >
                  {uploadReport.isPending ? (
                    <span className="flex items-center justify-center gap-2 text-sm text-white/60">
                      <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/30 border-t-white" />
                      Processing report...
                    </span>
                  ) : (
                    <>
                      <svg className="mx-auto h-6 w-6 text-white/40" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                        <path strokeLinecap="round" strokeLinejoin="round" d="M3 16.5v2.25A2.25 2.25 0 0 0 5.25 21h13.5A2.25 2.25 0 0 0 21 18.75V16.5m-13.5-9L12 3m0 0 4.5 4.5M12 3v13.5" />
                      </svg>
                      <p className="mt-1.5 text-sm text-white/50">
                        <span className="font-medium text-blue-400">
                          {reportResults.length > 0 ? "Upload another report" : "Upload credit report"}
                        </span> (PDF)
                      </p>
                    </>
                  )}
                </button>

                {uploadError && (
                  <p className="mt-2 text-sm text-red-400">{uploadError}</p>
                )}
                {uploadReport.isError && !uploadError && (
                  <p className="mt-2 text-sm text-red-400">
                    {uploadReport.error?.message ?? "Upload failed"}
                  </p>
                )}
              </div>

              {/* ── Or upload credit report ── */}
              <div className="mt-6 flex items-center gap-3">
                <div className="h-px flex-1 bg-white/15" />
                <span className="text-xs text-white/40">or</span>
                <div className="h-px flex-1 bg-white/15" />
              </div>

              <div className="mt-4">
                <input
                  ref={reportInputRef}
                  type="file"
                  accept=".pdf,application/pdf"
                  onChange={(e) => {
                    const file = e.target.files?.[0];
                    if (file) handleReportFile(file);
                    if (reportInputRef.current) reportInputRef.current.value = "";
                  }}
                  className="hidden"
                />

                {/* Uploaded report results */}
                {reportResults.length > 0 && (
                  <div className="space-y-2 mb-3">
                    {reportResults.map((r, i) => (
                      <div key={i} className="rounded-xl border border-green-500/30 bg-green-500/10 p-3">
                        <div className="flex items-center gap-2">
                          <svg className="h-4 w-4 text-green-400 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                            <path strokeLinecap="round" strokeLinejoin="round" d="M9 12.75 11.25 15 15 9.75M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z" />
                          </svg>
                          <p className="text-xs font-medium text-green-300">
                            {r.bureau ? `${r.bureau.charAt(0).toUpperCase() + r.bureau.slice(1)}` : "Report"} — {r.scores_created} score{r.scores_created !== 1 ? "s" : ""}, {r.accounts_created} account{r.accounts_created !== 1 ? "s" : ""}
                          </p>
                        </div>
                      </div>
                    ))}
                  </div>
                )}

                {/* Upload button (always shown for adding more) */}
                <button
                  onClick={() => reportInputRef.current?.click()}
                  disabled={uploadReport.isPending}
                  className="w-full rounded-xl border border-dashed border-white/20 py-4 text-center transition-colors hover:border-white/40 hover:bg-white/[0.03] disabled:opacity-60"
                >
                  {uploadReport.isPending ? (
                    <span className="flex items-center justify-center gap-2 text-sm text-white/60">
                      <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/30 border-t-white" />
                      Processing report...
                    </span>
                  ) : (
                    <>
                      <svg className="mx-auto h-6 w-6 text-white/40" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                        <path strokeLinecap="round" strokeLinejoin="round" d="M3 16.5v2.25A2.25 2.25 0 0 0 5.25 21h13.5A2.25 2.25 0 0 0 21 18.75V16.5m-13.5-9L12 3m0 0 4.5 4.5M12 3v13.5" />
                      </svg>
                      <p className="mt-1.5 text-sm text-white/50">
                        <span className="font-medium text-blue-400">
                          {reportResults.length > 0 ? "Upload another report" : "Upload credit report"}
                        </span> (PDF)
                      </p>
                    </>
                  )}
                </button>

                {uploadError && (
                  <p className="mt-2 text-sm text-red-400">{uploadError}</p>
                )}
                {uploadReport.isError && !uploadError && (
                  <p className="mt-2 text-sm text-red-400">
                    {uploadReport.error?.message ?? "Upload failed"}
                  </p>
                )}
              </div>

              <button
                onClick={() => setSlide(2)}
                disabled={!canContinueFromScore}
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

              <p className="mt-1 text-xs text-white/30">Select one or both</p>

              <div className="mt-5 space-y-3">
                {GOAL_TYPES.filter((g) => g.value !== "mortgage_readiness").map((goal) => {
                  const selected = goalType.includes(goal.value);
                  return (
                    <button
                      key={goal.value}
                      onClick={() => toggleGoal(goal.value)}
                      className={`flex w-full items-center gap-4 rounded-xl border p-4 text-left transition-colors ${
                        selected
                          ? "border-blue-500/60 bg-blue-600/15"
                          : "border-white/[0.15] bg-white/[0.05] hover:bg-white/[0.08]"
                      }`}
                    >
                      <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-white/10 text-white/70">
                        <GoalIcon icon={goal.icon} />
                      </div>
                      <div className="flex-1">
                        <p className="text-sm font-medium text-white">{goal.label}</p>
                        <p className="mt-0.5 text-xs text-white/40">{goal.description}</p>
                      </div>
                      {/* Checkbox indicator */}
                      <div className={`flex h-5 w-5 shrink-0 items-center justify-center rounded-md border transition-colors ${
                        selected
                          ? "border-blue-500 bg-blue-500"
                          : "border-white/20 bg-transparent"
                      }`}>
                        {selected && (
                          <svg className="h-3 w-3 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={3}>
                            <path strokeLinecap="round" strokeLinejoin="round" d="M4.5 12.75l6 6 9-13.5" />
                          </svg>
                        )}
                      </div>
                    </button>
                  );
                })}

                {/* Mortgage Ready — coming soon, grayed out at bottom */}
                <div
                  className="flex w-full items-center gap-4 rounded-xl border border-white/[0.08] bg-white/[0.02] p-4 text-left opacity-50 cursor-not-allowed"
                >
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-white/[0.06] text-white/30">
                    <GoalIcon icon="home" />
                  </div>
                  <div className="flex-1">
                    <p className="text-sm font-medium text-white/50">Mortgage Ready</p>
                    <p className="mt-0.5 text-xs text-white/25">Optimize your score for a home purchase</p>
                  </div>
                  <span className="shrink-0 rounded-full border border-white/10 bg-white/[0.04] px-2.5 py-0.5 text-[10px] font-medium uppercase tracking-wider text-white/35">
                    Coming Soon
                  </span>
                </div>
              </div>

              <button
                onClick={() => setSlide(4)}
                disabled={goalType.length === 0}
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
                  <p className="text-xs text-white/40">Scores</p>
                  <p className="text-sm font-medium text-white">
                    {addedScores.length > 0 && `${addedScores.length} manual`}
                    {addedScores.length > 0 && reportResults.length > 0 && " + "}
                    {reportResults.length > 0 && `${reportResults.length} imported`}
                    {addedScores.length === 0 && reportResults.length === 0 && "—"}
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
                  <p className="text-sm font-medium text-white">{goalLabels.join(" + ") || "—"}</p>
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
