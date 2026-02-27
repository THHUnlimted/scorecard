/**
 * State-to-UI mapping for the dispute workflow state machine.
 * Each state has a defined visual treatment: dot color, label, description.
 */

import type { DotVariant } from "@/components/shared/timeline/types";
export type { DotVariant } from "@/components/shared/timeline/types";

export interface StateDisplay {
  label: string;
  description: string;
  dotVariant: DotVariant;
  /** Tailwind color classes for the dot */
  dotColor: string;
  /** Whether this is a terminal state */
  terminal: boolean;
}

const stateDisplayMap: Record<string, StateDisplay> = {
  identified: {
    label: "Identified",
    description: "Disputable item flagged for review",
    dotVariant: "filled",
    dotColor: "bg-electric-blue",
    terminal: false,
  },
  evidence_gathering: {
    label: "Evidence Gathering",
    description: "Compiling supporting documentation",
    dotVariant: "progress",
    dotColor: "bg-electric-blue",
    terminal: false,
  },
  letter_drafted: {
    label: "Letter Drafted",
    description: "Dispute letter generated and ready for review",
    dotVariant: "progress",
    dotColor: "bg-electric-blue",
    terminal: false,
  },
  revision_requested: {
    label: "Revision Requested",
    description: "Letter revision in progress",
    dotVariant: "progress",
    dotColor: "bg-amber-gold",
    terminal: false,
  },
  letter_sent: {
    label: "Letter Sent",
    description: "Dispute letter dispatched to recipient",
    dotVariant: "filled",
    dotColor: "bg-electric-blue",
    terminal: false,
  },
  awaiting_response: {
    label: "Awaiting Response",
    description: "Waiting for bureau or creditor response (30-day FCRA window)",
    dotVariant: "progress",
    dotColor: "bg-amber-gold",
    terminal: false,
  },
  response_received: {
    label: "Response Received",
    description: "Bureau or creditor has responded",
    dotVariant: "filled",
    dotColor: "bg-electric-blue",
    terminal: false,
  },
  under_review: {
    label: "Under Review",
    description: "Response is being reviewed",
    dotVariant: "progress",
    dotColor: "bg-amber-gold",
    terminal: false,
  },
  escalated: {
    label: "Escalated",
    description: "No response within 30-day FCRA deadline",
    dotVariant: "filled",
    dotColor: "bg-red-500",
    terminal: false,
  },
  resolved_success: {
    label: "Resolved - Success",
    description: "Disputed item corrected or removed",
    dotVariant: "filled",
    dotColor: "bg-green-500",
    terminal: false,
  },
  resolved_denied: {
    label: "Resolved - Denied",
    description: "Dispute was denied by the bureau or creditor",
    dotVariant: "filled",
    dotColor: "bg-red-500",
    terminal: true,
  },
  cross_bureau_check: {
    label: "Cross-Bureau Check",
    description: "Checking other bureaus for the same issue",
    dotVariant: "progress",
    dotColor: "bg-electric-blue",
    terminal: false,
  },
  fully_resolved: {
    label: "Fully Resolved",
    description: "Issue resolved across all applicable bureaus",
    dotVariant: "filled",
    dotColor: "bg-green-500",
    terminal: true,
  },
  dismissed: {
    label: "Dismissed",
    description: "Dispute was dismissed by the user",
    dotVariant: "empty",
    dotColor: "bg-gray-400",
    terminal: true,
  },
  abandoned: {
    label: "Abandoned",
    description: "Evidence gathering was abandoned",
    dotVariant: "empty",
    dotColor: "bg-gray-400",
    terminal: true,
  },
  cfpb_complaint_filed: {
    label: "CFPB Complaint Filed",
    description: "Complaint filed with the Consumer Financial Protection Bureau",
    dotVariant: "filled",
    dotColor: "bg-red-500",
    terminal: true,
  },
  legal_referral: {
    label: "Legal Referral",
    description: "Case referred for legal action",
    dotVariant: "filled",
    dotColor: "bg-red-500",
    terminal: true,
  },
};

export function getStateDisplay(state: string): StateDisplay {
  return (
    stateDisplayMap[state] ?? {
      label: state.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()),
      description: "",
      dotVariant: "empty" as DotVariant,
      dotColor: "bg-gray-400",
      terminal: false,
    }
  );
}

/** Human-readable trigger labels for action buttons */
export const triggerLabels: Record<string, string> = {
  begin_evidence: "Begin Evidence Gathering",
  dismiss: "Dismiss",
  draft_letter: "Draft Letter",
  abandon: "Abandon",
  send_letter: "Send Letter",
  request_revision: "Request Revision",
  confirm_dispatch: "Confirm Dispatch",
  receive_response: "Received Response",
  escalate_timeout: "Escalate (Timeout)",
  resolve_success: "Mark Resolved - Success",
  resolve_denied: "Mark Resolved - Denied",
  mark_under_review: "Mark Under Review",
  file_cfpb_complaint: "File CFPB Complaint",
  refer_legal: "Refer to Legal",
  check_cross_bureau: "Check Other Bureaus",
  fully_resolve: "Fully Resolve",
};

export function getTriggerLabel(trigger: string): string {
  return (
    triggerLabels[trigger] ??
    trigger.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase())
  );
}

/** Bureau display names */
export function formatBureau(bureau: string): string {
  const bureauNames: Record<string, string> = {
    experian: "Experian",
    equifax: "Equifax",
    transunion: "TransUnion",
    creditor: "Creditor",
    cfpb: "CFPB",
  };
  return bureauNames[bureau.toLowerCase()] ?? bureau;
}

/** Letter type display names */
export function formatLetterType(letterType: string): string {
  const types: Record<string, string> = {
    goodwill_adjustment: "Goodwill Adjustment",
    cfpb_complaint: "CFPB Complaint",
    adverse_action_response: "Adverse Action Response",
    pay_for_delete: "Pay-for-Delete Request",
    bureau_dispute: "Bureau Dispute",
  };
  return types[letterType] ?? letterType.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

/** Gap type display names */
export function formatGapType(gapType: string): string {
  const types: Record<string, string> = {
    missing_at_bureau: "Missing at Bureau",
    balance_mismatch: "Balance Mismatch",
    status_mismatch: "Status Mismatch",
  };
  return types[gapType] ?? gapType.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}
