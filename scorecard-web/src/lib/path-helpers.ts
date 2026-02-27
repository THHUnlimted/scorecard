import type { DotVariant } from "@/components/shared/timeline";

// ── Strategy display ────────────────────────────────────────────

export interface StrategyDisplay {
  label: string;
  description: string;
  color: string;
  accentBorder: string;
  iconPath: string;
}

const strategyMap: Record<string, StrategyDisplay> = {
  recommended: {
    label: "Recommended",
    description: "Balanced approach with steady, reliable progress",
    color: "bg-electric-blue text-white",
    accentBorder: "border-electric-blue",
    iconPath:
      "M9 12.75L11.25 15 15 9.75m-3-7.036A11.959 11.959 0 013.598 6 11.99 11.99 0 003 9.749c0 5.592 3.824 10.29 9 11.623 5.176-1.332 9-6.03 9-11.622 0-1.31-.21-2.571-.598-3.751h-.152c-3.196 0-6.1-1.248-8.25-3.285z",
  },
  faster: {
    label: "Faster",
    description: "Aggressive strategy for quicker results",
    color: "bg-amber-gold text-white",
    accentBorder: "border-amber-gold",
    iconPath: "M3.75 13.5l10.5-11.25L12 10.5h8.25L9.75 21.75 12 13.5H3.75z",
  },
  risky: {
    label: "Risky",
    description: "High reward potential with increased risk",
    color: "bg-red-500 text-white",
    accentBorder: "border-red-500",
    iconPath:
      "M15.362 5.214A8.252 8.252 0 0112 21 8.25 8.25 0 016.038 7.048 8.287 8.287 0 009 9.6a8.983 8.983 0 013.361-6.867 8.21 8.21 0 003 2.48z",
  },
};

export function getStrategyDisplay(strategy: string): StrategyDisplay {
  return (
    strategyMap[strategy] ?? {
      label: strategy,
      description: "",
      color: "bg-gray-500 text-white",
      accentBorder: "border-gray-500",
      iconPath:
        "M9.879 7.519c1.171-1.025 3.071-1.025 4.242 0 1.172 1.025 1.172 2.687 0 3.712-.203.179-.43.326-.67.442-.745.361-1.45.999-1.45 1.827v.75M21 12a9 9 0 11-18 0 9 9 0 0118 0zm-9 5.25h.008v.008H12v-.008z",
    }
  );
}

// ── Step status display ─────────────────────────────────────────

export interface StepStatusDisplay {
  label: string;
  dotVariant: DotVariant;
  dotColor: string;
  pulsing: boolean;
  muted: boolean;
}

const stepStatusMap: Record<string, StepStatusDisplay> = {
  completed: {
    label: "Completed",
    dotVariant: "filled",
    dotColor: "bg-green-500",
    pulsing: false,
    muted: false,
  },
  in_progress: {
    label: "In Progress",
    dotVariant: "progress",
    dotColor: "bg-electric-blue",
    pulsing: true,
    muted: false,
  },
  available: {
    label: "Available",
    dotVariant: "empty",
    dotColor: "bg-electric-blue",
    pulsing: false,
    muted: false,
  },
  pending: {
    label: "Pending",
    dotVariant: "empty",
    dotColor: "bg-gray-300",
    pulsing: false,
    muted: false,
  },
  locked: {
    label: "Locked",
    dotVariant: "empty",
    dotColor: "bg-gray-300",
    pulsing: false,
    muted: true,
  },
  failed: {
    label: "Failed",
    dotVariant: "filled",
    dotColor: "bg-red-500",
    pulsing: false,
    muted: false,
  },
  skipped: {
    label: "Skipped",
    dotVariant: "filled",
    dotColor: "bg-gray-400",
    pulsing: false,
    muted: false,
  },
};

export function getStepStatusDisplay(status: string): StepStatusDisplay {
  return (
    stepStatusMap[status] ?? {
      label: status,
      dotVariant: "empty" as DotVariant,
      dotColor: "bg-gray-300",
      pulsing: false,
      muted: false,
    }
  );
}

// ── Action type labels ──────────────────────────────────────────

const actionTypeLabels: Record<string, string> = {
  pay_down_balance: "Pay Down Balance",
  open_account: "Open Account",
  close_account: "Close Account",
  dispute_item: "Dispute Item",
  become_authorized_user: "Become Authorized User",
  request_credit_limit_increase: "Request Credit Limit Increase",
};

export function getActionTypeLabel(actionType: string): string {
  return actionTypeLabels[actionType] ?? actionType.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

// ── Verification type labels ────────────────────────────────────

const verificationLabels: Record<string, string> = {
  self_reported: "Self-Reported",
  score_check: "Score Check",
  account_update: "Account Update",
  document_upload: "Document Upload",
};

export function getVerificationLabel(type: string): string {
  return verificationLabels[type] ?? type.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}
