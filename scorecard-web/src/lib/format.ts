/**
 * Shared date/time formatting utilities and enum display name mappings.
 */

import type {
  AccountType,
  PaymentStatus,
  ProductType,
  ProductCategory,
  DataConfidence,
  GoalType,
  PathStrategy,
  OutcomeStatus,
} from "./enums";

export function formatDate(isoString: string): string {
  try {
    const date = new Date(isoString);
    return date.toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      year: "numeric",
      hour: "numeric",
      minute: "2-digit",
    });
  } catch {
    return isoString;
  }
}

// ---------------------------------------------------------------------------
// Enum display name mappings
// ---------------------------------------------------------------------------

/** Human-readable scoring model names (e.g. "fico_8" → "FICO® 8") */
export const SCORING_MODEL_DISPLAY: Record<string, string> = {
  fico_2: "FICO\u00AE 2",
  fico_4: "FICO\u00AE 4",
  fico_5: "FICO\u00AE 5",
  fico_8: "FICO\u00AE 8",
  fico_auto_8: "FICO\u00AE Auto 8",
  fico_bankcard_8: "FICO\u00AE Bankcard 8",
  vantage_3: "VantageScore 3.0",
  vantage_4: "VantageScore 4.0",
};

/** Human-readable bureau names */
export const BUREAU_DISPLAY: Record<string, string> = {
  transunion: "TransUnion",
  equifax: "Equifax",
  experian: "Experian",
};

/** Format a scoring model key for display */
export function formatScoringModel(model: string): string {
  return SCORING_MODEL_DISPLAY[model.toLowerCase()] ?? model.replace(/_/g, " ").toUpperCase();
}

/** Format a bureau key for display */
export function formatBureau(bureau: string): string {
  return BUREAU_DISPLAY[bureau.toLowerCase()] ?? bureau.charAt(0).toUpperCase() + bureau.slice(1);
}

/**
 * Generic formatter: replace underscores with spaces and capitalize words.
 * Use for enum values without a dedicated mapping (e.g. category, product_type).
 */
export function formatEnumLabel(value: string): string {
  return value
    .replace(/_/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

/** Human-readable account type names */
export const ACCOUNT_TYPE_DISPLAY: Record<AccountType, string> = {
  credit_card: "Credit Card",
  auto_loan: "Auto Loan",
  mortgage: "Mortgage",
  student_loan: "Student Loan",
  personal_loan: "Personal Loan",
  home_equity: "Home Equity",
  collection: "Collection",
  other: "Other",
};

/** Human-readable payment status names */
export const PAYMENT_STATUS_DISPLAY: Record<PaymentStatus, string> = {
  current: "Current",
  late_30: "30 Days Late",
  late_60: "60 Days Late",
  late_90: "90 Days Late",
  late_120: "120 Days Late",
  late_150: "150 Days Late",
  late_180: "180 Days Late",
  collection: "Collection",
  charge_off: "Charge Off",
  closed: "Closed",
};

/** Human-readable product type names */
export const PRODUCT_TYPE_DISPLAY: Record<ProductType, string> = {
  credit_card: "Credit Card",
  personal_loan: "Personal Loan",
  auto_loan: "Auto Loan",
  secured_card: "Secured Card",
};

/** Human-readable product category names */
export const PRODUCT_CATEGORY_DISPLAY: Record<ProductCategory, string> = {
  travel: "Travel",
  cash_back: "Cash Back",
  balance_transfer: "Balance Transfer",
  student: "Student",
  business: "Business",
  secured: "Secured",
  rewards: "Rewards",
};

/** Human-readable data confidence names */
export const DATA_CONFIDENCE_DISPLAY: Record<DataConfidence, string> = {
  verified: "Verified",
  community: "Community",
  estimated: "Estimated",
};

/** Human-readable goal type names */
export const GOAL_TYPE_DISPLAY: Record<GoalType, string> = {
  mortgage_readiness: "Mortgage Readiness",
  general_improvement: "General Improvement",
  card_approval: "Card Approval",
};

/** Human-readable path strategy names */
export const PATH_STRATEGY_DISPLAY: Record<PathStrategy, string> = {
  recommended: "Recommended",
  faster: "Faster",
  risky: "Risky",
};

/** Human-readable outcome status names */
export const OUTCOME_STATUS_DISPLAY: Record<OutcomeStatus, string> = {
  approved: "Approved",
  denied: "Denied",
  pending: "Pending",
};

/** Format an account type for display */
export function formatAccountType(type: string): string {
  return ACCOUNT_TYPE_DISPLAY[type as AccountType] ?? formatEnumLabel(type);
}

/** Format a payment status for display */
export function formatPaymentStatus(status: string): string {
  return PAYMENT_STATUS_DISPLAY[status as PaymentStatus] ?? formatEnumLabel(status);
}

/** Format a product type for display */
export function formatProductType(type: string): string {
  return PRODUCT_TYPE_DISPLAY[type as ProductType] ?? formatEnumLabel(type);
}

/** Format a product category for display */
export function formatProductCategory(category: string): string {
  return PRODUCT_CATEGORY_DISPLAY[category as ProductCategory] ?? formatEnumLabel(category);
}

/** Relative time string: "just now", "5m", "3h", "2d" */
export function timeAgo(dateStr: string): string {
  const diff = Date.now() - new Date(dateStr).getTime();
  const minutes = Math.floor(diff / 60000);
  if (minutes < 1) return "just now";
  if (minutes < 60) return `${minutes}m`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours}h`;
  const days = Math.floor(hours / 24);
  return `${days}d`;
}
