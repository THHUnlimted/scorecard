// ─── Score source → model/bureau mapping constants ─────────────

export interface ScoreSource {
  id: string;
  label: string;
  description: string;
  scoringModel: string | null; // null = user picks
  bureau: string | null; // null = user picks
}

export const SCORE_SOURCES: ScoreSource[] = [
  {
    id: "creditwise",
    label: "CreditWise",
    description: "Capital One's free score tool",
    scoringModel: "vantage_3",
    bureau: "transunion",
  },
  {
    id: "credit_scorecard",
    label: "Credit Scorecard",
    description: "Discover's free FICO score",
    scoringModel: "fico_8",
    bureau: "transunion",
  },
  {
    id: "myfico",
    label: "myFICO",
    description: "Official FICO scores",
    scoringModel: "fico_8",
    bureau: null,
  },
  {
    id: "credit_karma",
    label: "Credit Karma",
    description: "Free VantageScore monitoring",
    scoringModel: "vantage_3",
    bureau: null,
  },
  {
    id: "experian_app",
    label: "Experian",
    description: "Experian's free FICO score",
    scoringModel: "fico_8",
    bureau: "experian",
  },
  {
    id: "other",
    label: "Other",
    description: "Bank app, statement, etc.",
    scoringModel: null,
    bureau: null,
  },
];

export const SCORING_MODELS = [
  { value: "fico_8", label: "FICO 8" },
  { value: "fico_9", label: "FICO 9" },
  { value: "vantage_3", label: "VantageScore 3.0" },
  { value: "vantage_4", label: "VantageScore 4.0" },
  { value: "fico_auto", label: "FICO Auto" },
  { value: "fico_bankcard", label: "FICO Bankcard" },
];

export const BUREAUS = [
  { value: "experian", label: "Experian" },
  { value: "equifax", label: "Equifax" },
  { value: "transunion", label: "TransUnion" },
];

export const GOAL_TYPES = [
  {
    value: "mortgage_readiness",
    label: "Mortgage Ready",
    description: "Optimize your score for a home purchase",
    icon: "home",
  },
  {
    value: "general_improvement",
    label: "Build My Score",
    description: "Improve your overall credit health",
    icon: "trending-up",
  },
  {
    value: "card_approval",
    label: "Card Approval",
    description: "Get approved for your next credit card",
    icon: "credit-card",
  },
];

export const ACCOUNT_TYPES = [
  { value: "credit_card", label: "Credit Card" },
  { value: "auto_loan", label: "Auto Loan" },
  { value: "mortgage", label: "Mortgage" },
  { value: "student_loan", label: "Student Loan" },
  { value: "personal_loan", label: "Personal Loan" },
  { value: "home_equity", label: "Home Equity" },
  { value: "collection", label: "Collection" },
  { value: "other", label: "Other" },
];
