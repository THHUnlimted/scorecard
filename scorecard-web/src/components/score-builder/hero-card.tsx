"use client";

import { ApprovalBadge } from "./approval-badge";

interface HeroCardProps {
  brand: string;
  name: string;
  approvalLevel: "Outstanding" | "Very Good" | "Good" | "Fair";
  offerUrl: string;
}

export function HeroCard({ brand, name, approvalLevel, offerUrl }: HeroCardProps) {
  return (
    <div
      className="relative overflow-hidden rounded-card bg-gradient-to-br from-navy via-electric-blue to-navy p-6 text-white shadow-xl"
      role="banner"
      aria-label={`${brand} ${name} card`}
    >
      {/* Vortex background effect */}
      <div
        className="absolute inset-0 opacity-20"
        style={{
          background:
            "radial-gradient(circle at 30% 40%, rgba(0,64,255,0.4) 0%, transparent 50%), radial-gradient(circle at 70% 60%, rgba(0,85,255,0.3) 0%, transparent 50%)",
        }}
        aria-hidden="true"
      />
      <div className="relative z-10">
        <ApprovalBadge level={approvalLevel} />
        <div className="mt-4">
          <p className="text-sm font-medium text-white/70">{brand}</p>
          <h2 className="font-display text-2xl font-bold">{name}</h2>
        </div>
        <a
          href={offerUrl}
          className="mt-4 inline-flex items-center rounded-full bg-white px-5 py-2 text-sm font-semibold text-navy transition-opacity hover:opacity-90"
          aria-label={`View offer for ${brand} ${name}`}
        >
          View Offer
          <svg
            className="ml-1 h-4 w-4"
            fill="none"
            viewBox="0 0 24 24"
            strokeWidth={2}
            stroke="currentColor"
            aria-hidden="true"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M13.5 4.5L21 12m0 0l-7.5 7.5M21 12H3"
            />
          </svg>
        </a>
      </div>
    </div>
  );
}
