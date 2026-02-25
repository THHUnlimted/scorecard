"use client";

import { ApiError } from "@/lib/api-client";

interface ErrorDisplayProps {
  error: Error | null;
  onRetry?: () => void;
}

export function ErrorDisplay({ error, onRetry }: ErrorDisplayProps) {
  if (!error) return null;

  const isApiError = error instanceof ApiError;

  return (
    <div className="rounded-card bg-white p-6 shadow-lg" role="alert">
      <div className="flex items-start gap-3">
        <div className="mt-0.5 h-5 w-5 shrink-0 rounded-full bg-red-100 flex items-center justify-center">
          <span className="text-red-600 text-xs font-bold">!</span>
        </div>
        <div className="flex-1">
          <h3 className="text-sm font-semibold text-gray-900">
            {isApiError ? `Error: ${error.errorCode}` : "Something went wrong"}
          </h3>
          <p className="mt-1 text-sm text-gray-600">{error.message}</p>
          {isApiError && (
            <p className="mt-1 text-xs text-gray-400">
              Correlation ID: {error.correlationId}
            </p>
          )}
          {onRetry && (
            <button
              onClick={onRetry}
              className="mt-3 text-sm font-medium text-electric-blue hover:text-electric-blue-light"
            >
              Try again
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
