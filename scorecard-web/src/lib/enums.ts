/**
 * Centralized enum definitions matching backend Python enums.
 *
 * Each enum is an `as const` object with a derived union type.
 * Import the union type for interface fields and the object for
 * iteration (dropdowns, filters, display maps).
 */

// ─── Base ──────────────────────────────────────────────────────

export const Bureau = {
  EXPERIAN: "experian",
  EQUIFAX: "equifax",
  TRANSUNION: "transunion",
} as const;
export type Bureau = (typeof Bureau)[keyof typeof Bureau];

// ─── Scores ────────────────────────────────────────────────────

export const ScoringModel = {
  FICO_8: "fico_8",
  FICO_AUTO_8: "fico_auto_8",
  FICO_BANKCARD_8: "fico_bankcard_8",
  FICO_2: "fico_2",
  FICO_4: "fico_4",
  FICO_5: "fico_5",
  VANTAGE_3: "vantage_3",
  VANTAGE_4: "vantage_4",
} as const;
export type ScoringModel = (typeof ScoringModel)[keyof typeof ScoringModel];

export const ScoreSource = {
  MANUAL_ENTRY: "manual_entry",
  CREDIT_REPORT_IMPORT: "credit_report_import",
  MONITORING_SERVICE: "monitoring_service",
} as const;
export type ScoreSource = (typeof ScoreSource)[keyof typeof ScoreSource];

// ─── Accounts ──────────────────────────────────────────────────

export const AccountType = {
  CREDIT_CARD: "credit_card",
  AUTO_LOAN: "auto_loan",
  MORTGAGE: "mortgage",
  STUDENT_LOAN: "student_loan",
  PERSONAL_LOAN: "personal_loan",
  HOME_EQUITY: "home_equity",
  COLLECTION: "collection",
  OTHER: "other",
} as const;
export type AccountType = (typeof AccountType)[keyof typeof AccountType];

export const PaymentStatus = {
  CURRENT: "current",
  LATE_30: "late_30",
  LATE_60: "late_60",
  LATE_90: "late_90",
  LATE_120: "late_120",
  LATE_150: "late_150",
  LATE_180: "late_180",
  COLLECTION: "collection",
  CHARGE_OFF: "charge_off",
  CLOSED: "closed",
} as const;
export type PaymentStatus = (typeof PaymentStatus)[keyof typeof PaymentStatus];

// ─── Products ──────────────────────────────────────────────────

export const ProductType = {
  CREDIT_CARD: "credit_card",
  PERSONAL_LOAN: "personal_loan",
  AUTO_LOAN: "auto_loan",
  SECURED_CARD: "secured_card",
} as const;
export type ProductType = (typeof ProductType)[keyof typeof ProductType];

export const ProductCategory = {
  TRAVEL: "travel",
  CASH_BACK: "cash_back",
  BALANCE_TRANSFER: "balance_transfer",
  STUDENT: "student",
  BUSINESS: "business",
  SECURED: "secured",
  REWARDS: "rewards",
} as const;
export type ProductCategory = (typeof ProductCategory)[keyof typeof ProductCategory];

export const DataConfidence = {
  VERIFIED: "verified",
  COMMUNITY: "community",
  ESTIMATED: "estimated",
} as const;
export type DataConfidence = (typeof DataConfidence)[keyof typeof DataConfidence];

// ─── Paths ─────────────────────────────────────────────────────

export const GoalType = {
  MORTGAGE_READINESS: "mortgage_readiness",
  GENERAL_IMPROVEMENT: "general_improvement",
  CARD_APPROVAL: "card_approval",
} as const;
export type GoalType = (typeof GoalType)[keyof typeof GoalType];

export const PathStrategy = {
  RECOMMENDED: "recommended",
  FASTER: "faster",
  RISKY: "risky",
} as const;
export type PathStrategy = (typeof PathStrategy)[keyof typeof PathStrategy];

export const PathStatus = {
  ACTIVE: "active",
  COMPLETED: "completed",
  ABANDONED: "abandoned",
  SUPERSEDED: "superseded",
} as const;
export type PathStatus = (typeof PathStatus)[keyof typeof PathStatus];

export const StepStatus = {
  LOCKED: "locked",
  AVAILABLE: "available",
  PENDING: "pending",
  IN_PROGRESS: "in_progress",
  COMPLETED: "completed",
  SKIPPED: "skipped",
  FAILED: "failed",
} as const;
export type StepStatus = (typeof StepStatus)[keyof typeof StepStatus];

// ─── Disputes ──────────────────────────────────────────────────

export const DisputeStatus = {
  IDENTIFIED: "identified",
  EVIDENCE_GATHERING: "evidence_gathering",
  LETTER_DRAFTED: "letter_drafted",
  LETTER_SENT: "letter_sent",
  AWAITING_RESPONSE: "awaiting_response",
  RESPONSE_RECEIVED: "response_received",
  ESCALATED: "escalated",
  RESOLVED_SUCCESS: "resolved_success",
  RESOLVED_DENIED: "resolved_denied",
  UNDER_REVIEW: "under_review",
  CROSS_BUREAU_CHECK: "cross_bureau_check",
  FULLY_RESOLVED: "fully_resolved",
  DISMISSED: "dismissed",
  ABANDONED: "abandoned",
  REVISION_REQUESTED: "revision_requested",
  CFPB_COMPLAINT_FILED: "cfpb_complaint_filed",
  LEGAL_REFERRAL: "legal_referral",
} as const;
export type DisputeStatus = (typeof DisputeStatus)[keyof typeof DisputeStatus];

// ─── Notifications ─────────────────────────────────────────────

export const NotificationType = {
  PATH_PROGRESS: "path_progress",
  RECALCULATION_ALERT: "recalculation_alert",
  PAYMENT_REMINDER: "payment_reminder",
  APPROVAL_THRESHOLD: "approval_threshold",
  REGULATORY_CHANGE: "regulatory_change",
} as const;
export type NotificationType = (typeof NotificationType)[keyof typeof NotificationType];

export const NotificationChannel = {
  IN_APP: "in_app",
  PUSH: "push",
  EMAIL: "email",
} as const;
export type NotificationChannel = (typeof NotificationChannel)[keyof typeof NotificationChannel];

export const DeliveryStatus = {
  PENDING: "pending",
  DELIVERED: "delivered",
  FAILED: "failed",
  READ: "read",
} as const;
export type DeliveryStatus = (typeof DeliveryStatus)[keyof typeof DeliveryStatus];

// ─── Outcomes ──────────────────────────────────────────────────

export const OutcomeStatus = {
  APPROVED: "approved",
  DENIED: "denied",
  PENDING: "pending",
} as const;
export type OutcomeStatus = (typeof OutcomeStatus)[keyof typeof OutcomeStatus];

// ─── Simulation ────────────────────────────────────────────────

export const SimulationActionType = {
  PAY_DOWN_BALANCE: "pay_down_balance",
  OPEN_ACCOUNT: "open_account",
  CLOSE_ACCOUNT: "close_account",
  DISPUTE_ITEM: "dispute_item",
  BECOME_AUTHORIZED_USER: "become_authorized_user",
  REQUEST_CREDIT_LIMIT_INCREASE: "request_credit_limit_increase",
} as const;
export type SimulationActionType = (typeof SimulationActionType)[keyof typeof SimulationActionType];

// ─── Report Import ─────────────────────────────────────────────

export const ImportStatus = {
  PROCESSING: "processing",
  COMPLETED: "completed",
  FAILED: "failed",
  DUPLICATE: "duplicate",
} as const;
export type ImportStatus = (typeof ImportStatus)[keyof typeof ImportStatus];
