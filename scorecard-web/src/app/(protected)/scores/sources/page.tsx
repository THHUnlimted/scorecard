"use client";

import Link from "next/link";
import { SCORE_SOURCE_DETAILS } from "@/lib/score-source-details";

export default function ScoreSourcesPage() {
  return (
    <div className="mx-auto max-w-2xl px-4 py-8">
      <Link
        href="/credit-builder/diagnostic"
        className="mb-4 inline-flex items-center gap-1 text-sm text-gray-500 transition-colors hover:text-electric-blue"
      >
        <svg
          className="h-4 w-4"
          viewBox="0 0 20 20"
          fill="currentColor"
          aria-hidden="true"
        >
          <path
            fillRule="evenodd"
            d="M12.79 5.23a.75.75 0 01-.02 1.06L8.832 10l3.938 3.71a.75.75 0 11-1.04 1.08l-4.5-4.25a.75.75 0 010-1.08l4.5-4.25a.75.75 0 011.06.02z"
            clipRule="evenodd"
          />
        </svg>
        Back
      </Link>

      <h1 className="font-display text-2xl font-bold text-navy">
        Where to Get Your Scores
      </h1>
      <p className="mt-2 text-sm text-gray-500">
        Scorecard works with scores you already have. Enter a score from any of
        these sources to get started.
      </p>

      {/* FICO 8 recommendation callout */}
      <div className="mt-6 rounded-lg border-l-4 border-electric-blue bg-blue-50 px-4 py-3">
        <p className="text-sm font-medium text-navy">
          We recommend FICO 8 scores
        </p>
        <p className="mt-1 text-xs text-gray-600">
          FICO 8 is the most widely used scoring model by lenders. For the most
          accurate simulations, enter a FICO 8 score from Experian, Equifax, or
          TransUnion.
        </p>
      </div>

      {/* Source cards */}
      <div className="mt-6 space-y-3">
        {SCORE_SOURCE_DETAILS.map((source) => (
          <div
            key={source.id}
            className="rounded-card bg-white p-5 shadow-lg"
          >
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-2">
                  <h2 className="text-sm font-semibold text-navy">
                    {source.name}
                  </h2>
                  <span
                    className={`shrink-0 rounded-full px-2 py-0.5 text-xs font-medium ${
                      source.isFree
                        ? "bg-green-100 text-green-700"
                        : "bg-amber-100 text-amber-700"
                    }`}
                  >
                    {source.isFree ? "Free" : "Paid"}
                  </span>
                </div>
                <p className="mt-1 text-xs text-gray-500">
                  {source.description}
                </p>
                <div className="mt-2 flex flex-wrap items-center gap-2">
                  <span className="text-xs text-gray-400">
                    {source.scoreType}
                  </span>
                  <span className="text-gray-300">·</span>
                  {source.bureaus.map((bureau) => (
                    <span
                      key={bureau}
                      className="rounded-full bg-scorecard-bg px-2 py-0.5 text-xs text-gray-600"
                    >
                      {bureau}
                    </span>
                  ))}
                </div>
                {source.priceNote && (
                  <p className="mt-1 text-xs text-amber-600">
                    {source.priceNote}
                  </p>
                )}
              </div>
              <a
                href={source.url}
                target="_blank"
                rel="noopener noreferrer"
                className="shrink-0 rounded-lg bg-electric-blue px-3 py-1.5 text-xs font-medium text-white transition-colors hover:bg-electric-blue-light"
              >
                Visit Site
              </a>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
