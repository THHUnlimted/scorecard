"use client";

import { useCallback, useState } from "react";
import { useCreateAccount } from "@/hooks/use-accounts";
import { ACCOUNT_TYPES } from "@/lib/score-sources";
import type { AccountType } from "@/lib/enums";

const LOAN_TYPES = new Set(["auto_loan", "mortgage", "student_loan", "personal_loan", "home_equity"]);

function PlusIcon({ className }: { className?: string }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      fill="none"
      viewBox="0 0 24 24"
      strokeWidth={1.5}
      stroke="currentColor"
      className={className}
    >
      <path strokeLinecap="round" strokeLinejoin="round" d="M12 4.5v15m7.5-7.5h-15" />
    </svg>
  );
}

function CheckCircleIcon({ className }: { className?: string }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      fill="none"
      viewBox="0 0 24 24"
      strokeWidth={1.5}
      stroke="currentColor"
      className={className}
    >
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M9 12.75 11.25 15 15 9.75M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z"
      />
    </svg>
  );
}

interface FormState {
  creditorName: string;
  accountType: string;
  balance: string;
  creditLimit: string;
  monthlyPayment: string;
}

const INITIAL_FORM: FormState = {
  creditorName: "",
  accountType: "credit_card",
  balance: "",
  creditLimit: "",
  monthlyPayment: "",
};

export function AddAccountCard() {
  const [isOpen, setIsOpen] = useState(false);
  const [form, setForm] = useState<FormState>(INITIAL_FORM);
  const [addedCount, setAddedCount] = useState(0);

  const createAccount = useCreateAccount();

  const isLoan = LOAN_TYPES.has(form.accountType);
  const canSubmit = form.creditorName.trim().length > 0 && !createAccount.isPending;

  const handleChange = useCallback(
    (field: keyof FormState) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
      setForm((prev) => ({ ...prev, [field]: e.target.value }));
    },
    []
  );

  const handleSubmit = useCallback(
    (e: React.FormEvent) => {
      e.preventDefault();
      if (!canSubmit) return;

      const rawBalance = form.balance ? parseFloat(form.balance) : null;
      const balance = rawBalance !== null && !isNaN(rawBalance) ? rawBalance : null;
      const rawLimit = form.creditLimit ? parseFloat(form.creditLimit) : null;
      const limit = rawLimit !== null && !isNaN(rawLimit) ? rawLimit : null;
      const rawPayment = form.monthlyPayment ? parseFloat(form.monthlyPayment) : null;
      const payment = rawPayment !== null && !isNaN(rawPayment) ? rawPayment : null;

      createAccount.mutate(
        {
          creditor_name: form.creditorName.trim(),
          account_type: form.accountType as AccountType,
          current_balance: balance,
          credit_limit: isLoan ? null : limit,
          monthly_payment: isLoan ? payment : null,
          payment_status: "current",
        },
        {
          onSuccess: () => {
            setForm(INITIAL_FORM);
            setAddedCount((c) => c + 1);
          },
        }
      );
    },
    [canSubmit, form, isLoan, createAccount]
  );

  return (
    <div id="accounts" className="bg-white rounded-[18px] shadow-sm border border-black/[0.04] p-5">
      <div className="flex items-center justify-between">
        <h3 className="font-display font-[800] text-[15px] text-navy">
          Add Account Manually
        </h3>
        {addedCount > 0 && !isOpen && (
          <span className="flex items-center gap-1 text-xs text-teal-600">
            <CheckCircleIcon className="w-3.5 h-3.5" />
            {addedCount} added
          </span>
        )}
      </div>

      {!isOpen ? (
        <button
          onClick={() => setIsOpen(true)}
          className="mt-3 w-full flex items-center justify-center gap-2 rounded-xl border-2 border-dashed border-gray-200 px-4 py-4 text-sm text-gray-500 hover:border-teal-300 hover:text-teal-700 hover:bg-gray-50 transition-all"
        >
          <PlusIcon className="w-5 h-5" />
          Add a credit account
        </button>
      ) : (
        <form onSubmit={handleSubmit} className="mt-3 space-y-3">
          {/* Creditor name */}
          <div>
            <label htmlFor="creditorName" className="block text-xs font-medium text-gray-500 mb-1">
              Creditor Name
            </label>
            <input
              id="creditorName"
              type="text"
              placeholder="e.g. Chase, Capital One"
              value={form.creditorName}
              onChange={handleChange("creditorName")}
              className="w-full rounded-lg border border-gray-200 px-3 py-2 text-sm text-gray-900 placeholder:text-gray-400 focus:border-teal-400 focus:ring-1 focus:ring-teal-400 outline-none"
              autoFocus
            />
          </div>

          {/* Account type */}
          <div>
            <label htmlFor="accountType" className="block text-xs font-medium text-gray-500 mb-1">
              Account Type
            </label>
            <select
              id="accountType"
              value={form.accountType}
              onChange={handleChange("accountType")}
              className="w-full rounded-lg border border-gray-200 px-3 py-2 text-sm text-gray-900 focus:border-teal-400 focus:ring-1 focus:ring-teal-400 outline-none bg-white"
            >
              {ACCOUNT_TYPES.map((t) => (
                <option key={t.value} value={t.value}>
                  {t.label}
                </option>
              ))}
            </select>
          </div>

          {/* Balance */}
          <div>
            <label htmlFor="balance" className="block text-xs font-medium text-gray-500 mb-1">
              Current Balance
            </label>
            <div className="relative">
              <span className="absolute left-3 top-1/2 -translate-y-1/2 text-sm text-gray-400">$</span>
              <input
                id="balance"
                type="number"
                min="0"
                step="0.01"
                placeholder="0.00"
                value={form.balance}
                onChange={handleChange("balance")}
                className="w-full rounded-lg border border-gray-200 pl-7 pr-3 py-2 text-sm text-gray-900 placeholder:text-gray-400 focus:border-teal-400 focus:ring-1 focus:ring-teal-400 outline-none"
              />
            </div>
          </div>

          {/* Credit limit — shown for credit cards */}
          {!isLoan && (
            <div>
              <label htmlFor="creditLimit" className="block text-xs font-medium text-gray-500 mb-1">
                Credit Limit
              </label>
              <div className="relative">
                <span className="absolute left-3 top-1/2 -translate-y-1/2 text-sm text-gray-400">$</span>
                <input
                  id="creditLimit"
                  type="number"
                  min="0"
                  step="0.01"
                  placeholder="0.00"
                  value={form.creditLimit}
                  onChange={handleChange("creditLimit")}
                  className="w-full rounded-lg border border-gray-200 pl-7 pr-3 py-2 text-sm text-gray-900 placeholder:text-gray-400 focus:border-teal-400 focus:ring-1 focus:ring-teal-400 outline-none"
                />
              </div>
            </div>
          )}

          {/* Monthly payment — shown for loans */}
          {isLoan && (
            <div>
              <label htmlFor="monthlyPayment" className="block text-xs font-medium text-gray-500 mb-1">
                Monthly Payment
              </label>
              <div className="relative">
                <span className="absolute left-3 top-1/2 -translate-y-1/2 text-sm text-gray-400">$</span>
                <input
                  id="monthlyPayment"
                  type="number"
                  min="0"
                  step="0.01"
                  placeholder="0.00"
                  value={form.monthlyPayment}
                  onChange={handleChange("monthlyPayment")}
                  className="w-full rounded-lg border border-gray-200 pl-7 pr-3 py-2 text-sm text-gray-900 placeholder:text-gray-400 focus:border-teal-400 focus:ring-1 focus:ring-teal-400 outline-none"
                />
              </div>
            </div>
          )}

          {/* Actions */}
          <div className="flex gap-2 pt-1">
            <button
              type="submit"
              disabled={!canSubmit}
              className="flex-1 rounded-lg bg-teal-600 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-teal-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              {createAccount.isPending ? "Adding..." : "Add Account"}
            </button>
            <button
              type="button"
              onClick={() => {
                setIsOpen(false);
                setForm(INITIAL_FORM);
              }}
              className="rounded-lg border border-gray-200 px-4 py-2 text-sm font-medium text-gray-600 hover:bg-gray-50 transition-colors"
            >
              Cancel
            </button>
          </div>
        </form>
      )}

      <p className="mt-3 text-xs text-gray-400 leading-relaxed">
        Add your credit cards, loans, and other accounts to improve diagnostic accuracy and get better recommendations.
      </p>
    </div>
  );
}
