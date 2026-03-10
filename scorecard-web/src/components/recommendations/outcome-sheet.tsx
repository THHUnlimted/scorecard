"use client";

import { useState } from "react";
import { useReportOutcome } from "@/hooks/use-outcomes";

interface OutcomeSheetProps {
  productId: string;
  productName: string;
  isOpen: boolean;
  onClose: () => void;
}

type OutcomeChoice = "approved" | "denied" | "pending" | null;

export function OutcomeSheet({ productId, productName, isOpen, onClose }: OutcomeSheetProps) {
  const [outcome, setOutcome] = useState<OutcomeChoice>(null);
  const [creditLineInput, setCreditLineInput] = useState("");
  const [denialReason, setDenialReason] = useState("");

  const reportMutation = useReportOutcome();

  if (!isOpen) return null;

  function handleSubmit() {
    if (!outcome) return;
    reportMutation.mutate(
      {
        product_id: productId,
        outcome,
        credit_line_amount:
          outcome === "approved" && creditLineInput
            ? Math.round(parseFloat(creditLineInput) * 100)
            : undefined,
        denial_reason: outcome === "denied" && denialReason ? denialReason : undefined,
      },
      {
        onSuccess: () => {
          onClose();
        },
      }
    );
  }

  const choiceStyles = (choice: OutcomeChoice) => {
    const base = "flex-1 rounded-lg px-4 py-2 text-sm font-semibold transition-colors border";
    if (outcome === choice) {
      switch (choice) {
        case "approved":
          return `${base} bg-green-500 text-white border-green-500`;
        case "denied":
          return `${base} bg-red-500 text-white border-red-500`;
        case "pending":
          return `${base} bg-amber-500 text-white border-amber-500`;
      }
    }
    return `${base} bg-white text-gray-700 border-gray-200 hover:bg-gray-50`;
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <div className="mx-4 w-full max-w-md rounded-card bg-white p-6 shadow-xl">
        <h2 className="font-display text-lg font-bold text-navy">
          How did your application go?
        </h2>
        <p className="mt-1 text-sm text-gray-600">{productName}</p>

        <div className="mt-5 flex gap-2">
          <button
            onClick={() => setOutcome("approved")}
            className={choiceStyles("approved")}
          >
            Approved
          </button>
          <button
            onClick={() => setOutcome("denied")}
            className={choiceStyles("denied")}
          >
            Denied
          </button>
          <button
            onClick={() => setOutcome("pending")}
            className={choiceStyles("pending")}
          >
            Pending
          </button>
        </div>

        {outcome === "approved" && (
          <div className="mt-4">
            <label
              htmlFor="credit-line"
              className="block text-sm font-medium text-gray-700"
            >
              Credit line amount (optional)
            </label>
            <div className="relative mt-1">
              <span className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400">
                $
              </span>
              <input
                id="credit-line"
                type="number"
                min="0"
                step="1"
                value={creditLineInput}
                onChange={(e) => setCreditLineInput(e.target.value)}
                placeholder="5000"
                className="w-full rounded-lg border border-gray-200 py-2 pl-7 pr-3 text-sm focus:border-electric-blue focus:outline-none focus:ring-1 focus:ring-electric-blue"
              />
            </div>
          </div>
        )}

        {outcome === "denied" && (
          <div className="mt-4">
            <label
              htmlFor="denial-reason"
              className="block text-sm font-medium text-gray-700"
            >
              Denial reason (optional)
            </label>
            <input
              id="denial-reason"
              type="text"
              value={denialReason}
              onChange={(e) => setDenialReason(e.target.value)}
              placeholder="e.g. insufficient credit history"
              className="mt-1 w-full rounded-lg border border-gray-200 px-3 py-2 text-sm focus:border-electric-blue focus:outline-none focus:ring-1 focus:ring-electric-blue"
            />
          </div>
        )}

        <div className="mt-6 flex gap-3">
          <button
            onClick={handleSubmit}
            disabled={!outcome || reportMutation.isPending}
            className="flex-1 rounded-lg bg-electric-blue px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-electric-blue-light disabled:opacity-50"
          >
            {reportMutation.isPending ? "Submitting..." : "Submit"}
          </button>
          <button
            onClick={onClose}
            className="rounded-lg border border-gray-200 px-4 py-2 text-sm font-medium text-gray-600 transition-colors hover:bg-gray-50"
          >
            Skip for now
          </button>
        </div>
      </div>
    </div>
  );
}
