"use client";

import { useState } from "react";
import { BUREAU_RESOURCES } from "@/lib/bureau-resources";

export function FilingResources() {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="rounded-card bg-white p-5 shadow-lg">
      <button
        onClick={() => setExpanded(!expanded)}
        className="flex w-full items-center justify-between text-left"
      >
        <div>
          <h2 className="text-sm font-semibold text-navy">
            Filing Resources
          </h2>
          <p className="mt-0.5 text-xs text-gray-500">
            Where to file disputes with each bureau
          </p>
        </div>
        <svg
          className={`h-5 w-5 shrink-0 text-gray-400 transition-transform ${expanded ? "rotate-180" : ""}`}
          viewBox="0 0 20 20"
          fill="currentColor"
          aria-hidden="true"
        >
          <path
            fillRule="evenodd"
            d="M5.23 7.21a.75.75 0 011.06.02L10 11.168l3.71-3.938a.75.75 0 111.08 1.04l-4.25 4.5a.75.75 0 01-1.08 0l-4.25-4.5a.75.75 0 01.02-1.06z"
            clipRule="evenodd"
          />
        </svg>
      </button>

      {expanded && (
        <div className="mt-4 space-y-3">
          {BUREAU_RESOURCES.map((resource) => (
            <div
              key={resource.bureau}
              className="rounded-lg border border-gray-100 p-4"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0 flex-1">
                  <h3 className="text-sm font-medium text-navy">
                    {resource.displayName}
                  </h3>
                  <p className="mt-1 text-xs text-gray-500">
                    {resource.mailingAddress}
                  </p>
                </div>
                <a
                  href={resource.onlinePortalUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="shrink-0 rounded-lg bg-electric-blue px-3 py-1.5 text-xs font-medium text-white transition-colors hover:bg-electric-blue-light"
                >
                  File Online
                </a>
              </div>
            </div>
          ))}

          <div className="border-t border-gray-100 pt-3">
            <a
              href="https://www.annualcreditreport.com"
              target="_blank"
              rel="noopener noreferrer"
              className="text-xs font-medium text-electric-blue transition-colors hover:text-electric-blue-light"
            >
              Get your free annual credit reports →
            </a>
          </div>
        </div>
      )}
    </div>
  );
}
