"use client";

import Link from "next/link";

const sections = [
  {
    label: "Credit Diagnostic",
    description: "See what's impacting your score",
    href: "/credit-builder/diagnostic",
  },
  {
    label: "Credit Paths",
    description: "Follow your personalized plan",
    href: "/credit-builder/paths",
  },
  {
    label: "Disputes",
    description: "Challenge errors on your report",
    href: "/disputes",
  },
] as const;

export default function CreditBuilderPage() {
  return (
    <div className="space-y-4 max-w-2xl mx-auto px-4 pt-8 pb-24">
      <h1 className="font-display font-black text-3xl text-[#111]">
        Credit Builder
      </h1>
      <p className="text-sm text-[#888]">Your credit improvement toolkit</p>
      <div className="space-y-3">
        {sections.map((s) => (
          <Link
            key={s.href}
            href={s.href}
            className="flex items-center justify-between bg-white rounded-[18px] shadow-sm p-5 border border-black/[0.04]"
          >
            <div>
              <span className="font-semibold text-[#111]">{s.label}</span>
              <span className="text-sm text-[#888] block">{s.description}</span>
            </div>
            <div className="w-7 h-7 rounded-full bg-[#f5f5f5] flex items-center justify-center flex-shrink-0">
              <svg width="10" height="10" viewBox="0 0 10 10" fill="none">
                <path
                  d="M3.5 2L6.5 5L3.5 8"
                  stroke="#999"
                  strokeWidth="1.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
