"use client";

import Link from "next/link";
import type { DisputeListItem, StepResponse } from "@/lib/api-client";
import { getStateDisplay } from "@/lib/dispute-states";
import { getStepStatusDisplay } from "@/lib/path-helpers";

interface CreditBuilderSummaryProps {
  disputes: DisputeListItem[];
  pathSteps: StepResponse[];
  isLoading: boolean;
}

type ItemType = "Dispute" | "Goodwill Letter" | "Tip";

interface SummaryItem {
  id: string;
  type: ItemType;
  name: string;
  dots: readonly (0 | 1 | 2)[];   // 0=empty, 1=progress, 2=filled
  statusText: string;
  isSuccess: boolean;
}

const typeColors: Record<ItemType, string> = {
  Dispute: "text-[#3380FF]",
  "Goodwill Letter": "text-[#22AA55]",
  Tip: "text-[#CC8800]",
};

// Pre-computed dot tuples keyed by [filledCount][isSuccess]
const DOT_TUPLES: Record<number, Record<string, readonly (0 | 1 | 2)[]>> = {
  0: { f: [0, 0, 0] as const, t: [0, 0, 0] as const },
  1: { f: [1, 0, 0] as const, t: [2, 0, 0] as const },
  2: { f: [2, 1, 0] as const, t: [2, 2, 0] as const },
  3: { f: [2, 2, 1] as const, t: [2, 2, 2] as const },
};

function getDots(filledCount: number, isSuccess: boolean): readonly (0 | 1 | 2)[] {
  return DOT_TUPLES[filledCount][isSuccess ? "t" : "f"];
}

// Canonical dispute states grouped by progress tier
const DISPUTE_EARLY_STATES = new Set(["identified", "evidence_gathering"]);
const DISPUTE_MID_STATES = new Set(["letter_drafted", "revision_requested", "letter_sent", "awaiting_response"]);
const DISPUTE_RESOLVED_STATES = new Set(["resolved_success", "resolved_denied", "fully_resolved"]);

const CARD_CLASS = "bg-white rounded-[18px] shadow-sm border border-black/[0.04] p-5";

function disputeToItem(d: DisputeListItem): SummaryItem {
  const state = d.current_state;
  let filledCount: number;
  if (DISPUTE_EARLY_STATES.has(state)) filledCount = 1;
  else if (DISPUTE_MID_STATES.has(state)) filledCount = 2;
  else filledCount = 3;

  const isSuccess = DISPUTE_RESOLVED_STATES.has(state);

  return {
    id: d.instance_id,
    type: "Dispute",
    name: d.creditor_name ?? d.error_type ?? "Unknown",
    dots: getDots(filledCount, isSuccess),
    statusText: getStateDisplay(state).label,
    isSuccess,
  };
}

function stepToItem(s: StepResponse): SummaryItem {
  const isGoodwill = s.action_type === "send_goodwill_letter" || s.action_type === "goodwill_adjustment";
  let filledCount: number;
  if (s.status === "available") filledCount = 0;
  else if (s.status === "in_progress") filledCount = 1;
  else if (s.status === "completed") filledCount = 3;
  else filledCount = 1;

  const isSuccess = s.status === "completed";

  return {
    id: s.id,
    type: isGoodwill ? "Goodwill Letter" : "Tip",
    name: s.title,
    dots: getDots(filledCount, isSuccess),
    statusText: getStepStatusDisplay(s.status).label,
    isSuccess,
  };
}

// Hoisted style lookups -- no closures created per render
const DOT_STYLES: Record<0 | 1 | 2, string> = {
  2: "w-[11px] h-[11px] rounded-full bg-[#22AA44]",
  1: "w-[11px] h-[11px] rounded-full bg-[#DDAA00] animate-pulse",
  0: "w-[11px] h-[11px] rounded-full border-2 border-[#ccc] bg-transparent",
};

const LINE_STYLES: Record<0 | 1 | 2, string> = {
  2: "flex-1 h-[2.5px] bg-[#22AA44]",
  1: "flex-1 h-[2.5px] bg-[#DDAA00]",
  0: "flex-1 h-[2.5px] bg-[#ccc]",
};

const SKELETON_KEYS = [0, 1, 2] as const;

function ProgressDots({ dots }: { dots: readonly (0 | 1 | 2)[] }) {
  return (
    <div className="flex items-center gap-0 w-[70px]">
      <div className={DOT_STYLES[dots[0]]} />
      <div className={LINE_STYLES[Math.min(dots[0], dots[1]) as 0 | 1 | 2]} />
      <div className={DOT_STYLES[dots[1]]} />
      <div className={LINE_STYLES[Math.min(dots[1], dots[2]) as 0 | 1 | 2]} />
      <div className={DOT_STYLES[dots[2]]} />
    </div>
  );
}

export function CreditBuilderSummary({
  disputes,
  pathSteps,
  isLoading,
}: CreditBuilderSummaryProps) {
  if (isLoading) {
    return (
      <div className={CARD_CLASS}>
        <div className="animate-pulse h-7 w-36 bg-gray-200 rounded mb-4" />
        <div className="space-y-3">
          {SKELETON_KEYS.map((i) => (
            <div key={i} className="animate-pulse h-14 bg-gray-100 rounded-xl" />
          ))}
        </div>
      </div>
    );
  }

  // Only transform up to 3 items total, avoiding full-array map + discard
  const items: SummaryItem[] = [];
  const maxItems = 3;
  const disputeLimit = Math.min(disputes.length, maxItems);
  for (let i = 0; i < disputeLimit; i++) {
    items.push(disputeToItem(disputes[i]));
  }
  const remaining = maxItems - items.length;
  if (remaining > 0) {
    const stepLimit = Math.min(pathSteps.length, remaining);
    for (let i = 0; i < stepLimit; i++) {
      items.push(stepToItem(pathSteps[i]));
    }
  }

  if (items.length === 0) {
    return (
      <Link href="/credit-builder">
        <div className={`${CARD_CLASS} flex items-center justify-between`}>
          <div>
            <h2 className="font-display font-[800] text-[26px] text-[#111] mb-1">
              Credit Builder
            </h2>
            <p className="text-sm text-[#888]">
              Start building your credit
            </p>
          </div>
          <div className="w-8 h-8 rounded-full bg-[#f5f5f5] flex items-center justify-center flex-shrink-0">
            <svg width="12" height="12" viewBox="0 0 10 10" fill="none">
              <path d="M3.5 2L6.5 5L3.5 8" stroke="#999" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </div>
        </div>
      </Link>
    );
  }

  return (
    <Link href="/credit-builder">
      <div className={CARD_CLASS}>
        <h2 className="font-display font-[800] text-[26px] text-[#111] mb-4">
          Credit Builder
        </h2>
        <div className="space-y-3">
          {items.map((item) => (
            <div key={item.id} className="flex items-center gap-3">
              <div className="flex-1 min-w-0">
                <span
                  className={`text-[10px] font-bold uppercase tracking-[1px] ${typeColors[item.type]}`}
                >
                  {item.type}
                </span>
                <div className="text-[15px] font-semibold text-[#111] truncate">
                  {item.name}
                </div>
                <div className="flex items-center gap-2.5 mt-1">
                  <ProgressDots dots={item.dots} />
                  <span
                    className={`text-[13px] ${
                      item.isSuccess
                        ? "text-[#22AA44] font-medium"
                        : "text-[#888]"
                    }`}
                  >
                    {item.statusText}
                  </span>
                </div>
              </div>
              <div className="w-7 h-7 rounded-full bg-[#f5f5f5] flex items-center justify-center flex-shrink-0">
                <svg width="10" height="10" viewBox="0 0 10 10" fill="none">
                  <path d="M3.5 2L6.5 5L3.5 8" stroke="#999" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </div>
            </div>
          ))}
        </div>
      </div>
    </Link>
  );
}
