"use client";

import { useState } from "react";
import { useAccounts } from "@/hooks/use-accounts";
import { useRunSimulation, useSimulationHistory } from "@/hooks/use-simulation";
import { useSimulationStore } from "@/stores/use-simulation-store";
import { getActionTypeLabel } from "@/lib/path-helpers";
import { formatDate } from "@/lib/format";
import { LoadingSpinner } from "@/components/ui/loading-spinner";
import { ErrorDisplay } from "@/components/ui/error-display";
import { ScoreRangeBar } from "@/components/credit-builder/score-range-bar";
import { SimulationDisclaimer } from "@/components/credit-builder/simulation-disclaimer";
import { ActionParamsForm } from "@/components/credit-builder/action-params-form";
import type { SimulationResult } from "@/lib/api-client";

const ACTION_TYPES = [
  "pay_down_balance",
  "open_account",
  "close_account",
  "dispute_item",
  "become_authorized_user",
  "request_credit_limit_increase",
] as const;

export default function SimulationPage() {
  const accountsQuery = useAccounts();
  const historyQuery = useSimulationHistory();
  const runSimulation = useRunSimulation();
  const { selectedAction, selectedAccounts, setAction, setAccounts } =
    useSimulationStore();
  const [actionParams, setActionParams] = useState<Record<string, unknown>>({});
  const [result, setResult] = useState<SimulationResult | null>(null);

  const accounts = accountsQuery.data?.accounts ?? [];
  const canRun = selectedAction && selectedAccounts.length > 0;

  function handleRun() {
    if (!selectedAction) return;
    runSimulation.mutate(
      {
        action_type: selectedAction,
        action_params: {
          ...actionParams,
          account_ids: selectedAccounts,
        },
      },
      {
        onSuccess: (data) => setResult(data),
      }
    );
  }

  function handleAccountToggle(accountId: string) {
    const next = selectedAccounts.includes(accountId)
      ? selectedAccounts.filter((id) => id !== accountId)
      : [...selectedAccounts, accountId];
    setAccounts(next);
  }

  return (
    <div className="mx-auto max-w-2xl px-4 py-8">
      <div className="mb-6">
        <h1 className="font-display text-2xl font-bold text-navy">
          Score Simulator
        </h1>
        <p className="mt-1 text-sm text-gray-500">
          Estimate the impact of financial actions on your credit scores
        </p>
      </div>

      {/* Action type selector */}
      <section className="mb-6">
        <h2 className="mb-2 text-xs font-semibold uppercase tracking-wide text-gray-500">
          Action Type
        </h2>
        <div className="grid grid-cols-2 gap-2">
          {ACTION_TYPES.map((type) => (
            <button
              key={type}
              onClick={() => {
                setAction(type);
                setActionParams({});
                setResult(null);
              }}
              className={`rounded-lg border px-3 py-2 text-left text-xs font-medium transition-colors ${
                selectedAction === type
                  ? "border-electric-blue bg-electric-blue/5 text-electric-blue"
                  : "border-gray-200 bg-white text-gray-600 hover:border-gray-300"
              }`}
              aria-label={`Select action: ${getActionTypeLabel(type)}`}
              aria-pressed={selectedAction === type}
            >
              {getActionTypeLabel(type)}
            </button>
          ))}
        </div>
      </section>

      {/* Action params form */}
      {selectedAction && (
        <section className="mb-6">
          <ActionParamsForm
            actionType={selectedAction}
            params={actionParams}
            onChange={setActionParams}
          />
        </section>
      )}

      {/* Account selector */}
      <section className="mb-6">
        <h2 className="mb-2 text-xs font-semibold uppercase tracking-wide text-gray-500">
          Select Accounts
        </h2>
        {accountsQuery.isPending ? (
          <LoadingSpinner size="sm" label="Loading accounts..." />
        ) : accountsQuery.isError ? (
          <ErrorDisplay
            error={accountsQuery.error}
            onRetry={() => accountsQuery.refetch()}
          />
        ) : accounts.length === 0 ? (
          <p className="text-xs text-gray-400">
            No accounts found. Add accounts first.
          </p>
        ) : (
          <div className="space-y-2">
            {accounts.map((account) => (
              <label
                key={account.id}
                className={`flex cursor-pointer items-center gap-3 rounded-lg border p-3 transition-colors ${
                  selectedAccounts.includes(account.id)
                    ? "border-electric-blue bg-electric-blue/5"
                    : "border-gray-200 bg-white hover:border-gray-300"
                }`}
              >
                <input
                  type="checkbox"
                  checked={selectedAccounts.includes(account.id)}
                  onChange={() => handleAccountToggle(account.id)}
                  className="h-4 w-4 rounded border-gray-300 text-electric-blue focus:ring-electric-blue"
                  aria-label={`Select ${account.creditor_name}`}
                />
                <div>
                  <span className="text-sm font-medium text-navy">
                    {account.creditor_name}
                  </span>
                  {account.account_number_last4 && (
                    <span className="ml-1 text-xs text-gray-400">
                      ••{account.account_number_last4}
                    </span>
                  )}
                </div>
              </label>
            ))}
          </div>
        )}
      </section>

      {/* Run button */}
      <button
        onClick={handleRun}
        disabled={!canRun || runSimulation.isPending}
        className="mb-8 w-full rounded-full bg-electric-blue py-3 text-sm font-semibold text-white transition-colors hover:bg-electric-blue-light disabled:opacity-50"
        aria-label="Run simulation"
      >
        {runSimulation.isPending ? "Running Simulation..." : "Run Simulation"}
      </button>

      {/* Results */}
      {runSimulation.isPending && !result && (
        <LoadingSpinner label="Simulating score impact..." />
      )}

      {runSimulation.isError && (
        <ErrorDisplay
          error={runSimulation.error}
          onRetry={handleRun}
        />
      )}

      {result && (
        <div className="space-y-4">
          {/* Score range bars */}
          <section>
            <h2 className="mb-2 text-xs font-semibold uppercase tracking-wide text-gray-500">
              Estimated Score Impact
            </h2>
            <div className="space-y-2">
              {result.score_ranges.map((range) => (
                <ScoreRangeBar key={range.scoring_model} range={range} />
              ))}
            </div>
          </section>

          {/* Confidence */}
          <div className="flex items-center gap-2">
            <span className="text-xs text-gray-500">Confidence:</span>
            <span
              className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                result.confidence_level === "high"
                  ? "bg-green-100 text-green-700"
                  : result.confidence_level === "medium"
                    ? "bg-amber-100 text-amber-700"
                    : "bg-red-100 text-red-700"
              }`}
            >
              {result.confidence_level}
            </span>
          </div>

          {/* AI explanation */}
          {result.explanation_text && (
            <section className="rounded-xl border border-gray-100 bg-white p-4 shadow-sm">
              <h2 className="text-xs font-semibold uppercase tracking-wide text-gray-500">
                Analysis
              </h2>
              <p className="mt-2 text-sm text-gray-700">
                {result.explanation_text}
              </p>
            </section>
          )}

          {/* Contributing factors */}
          {result.factors.length > 0 && (
            <section className="rounded-xl border border-gray-100 bg-white p-4 shadow-sm">
              <h2 className="text-xs font-semibold uppercase tracking-wide text-gray-500">
                Contributing Factors
              </h2>
              <ul className="mt-2 space-y-1">
                {result.factors.map((factor, i) => (
                  <li
                    key={i}
                    className="flex items-start gap-2 text-sm text-gray-700"
                  >
                    <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-electric-blue" />
                    {factor}
                  </li>
                ))}
              </ul>
            </section>
          )}

          {/* DISCLAIMER — CRITICAL: always visible, min 14px, high contrast */}
          <SimulationDisclaimer text={result.disclaimer_text} />
        </div>
      )}

      {/* History section */}
      {!result && !runSimulation.isPending && (
        <section>
          <h2 className="mb-3 text-xs font-semibold uppercase tracking-wide text-gray-500">
            Past Simulations
          </h2>
          {historyQuery.isPending ? (
            <LoadingSpinner size="sm" label="Loading history..." />
          ) : historyQuery.isError ? (
            <ErrorDisplay
              error={historyQuery.error}
              onRetry={() => historyQuery.refetch()}
            />
          ) : (historyQuery.data?.simulations ?? []).length === 0 ? (
            <p className="text-sm text-gray-400">
              Select an action and accounts to simulate score impact.
            </p>
          ) : (
            <div className="space-y-2">
              {historyQuery.data!.simulations.map((sim) => (
                <button
                  key={sim.simulation_id}
                  onClick={() => setResult(sim)}
                  className="block w-full rounded-lg border border-gray-200 bg-white p-3 text-left transition-shadow hover:shadow-md"
                  aria-label={`View simulation: ${getActionTypeLabel(sim.action_type)}`}
                >
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-medium text-navy">
                      {getActionTypeLabel(sim.action_type)}
                    </span>
                    <span className="text-xs text-gray-400">
                      {formatDate(sim.created_at)}
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-gray-500">
                    {sim.score_ranges.length} model
                    {sim.score_ranges.length !== 1 ? "s" : ""} estimated
                  </p>
                </button>
              ))}
            </div>
          )}
        </section>
      )}
    </div>
  );
}
