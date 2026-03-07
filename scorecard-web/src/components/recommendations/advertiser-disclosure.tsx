"use client";

import { useState } from "react";

export function AdvertiserDisclosure() {
  const [expanded, setExpanded] = useState(true);

  return (
    <div className="rounded-card border border-amber-200 bg-amber-50 p-4">
      <button
        onClick={() => setExpanded(!expanded)}
        className="flex w-full items-center justify-between text-left"
        aria-expanded={expanded}
      >
        <div className="flex items-center gap-2">
          <span className="flex h-5 w-5 items-center justify-center rounded-full bg-amber-200 text-xs font-bold text-amber-700">
            i
          </span>
          <span className="text-sm font-semibold text-amber-800">
            Advertiser Disclosure
          </span>
        </div>
        <span className="text-xs text-amber-600">{expanded ? "Hide" : "Show"}</span>
      </button>
      {expanded && (
        <p className="mt-2 text-xs leading-relaxed text-amber-700">
          Some of the card offers on this page are from our partners. We may
          receive compensation when you click on links to those products. This
          does not influence our evaluations or recommendations, which are based
          on your credit profile and publicly available data.
        </p>
      )}
    </div>
  );
}
