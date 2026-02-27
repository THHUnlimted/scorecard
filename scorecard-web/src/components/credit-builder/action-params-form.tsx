"use client";

interface ActionParamsFormProps {
  actionType: string;
  params: Record<string, unknown>;
  onChange: (params: Record<string, unknown>) => void;
}

/**
 * Dynamic form fields based on the selected simulation action type.
 */
export function ActionParamsForm({
  actionType,
  params,
  onChange,
}: ActionParamsFormProps) {
  function updateParam(key: string, value: string | number) {
    onChange({ ...params, [key]: value });
  }

  switch (actionType) {
    case "pay_down_balance":
      return (
        <div className="space-y-3">
          <label className="block">
            <span className="text-xs font-medium text-gray-600">
              Payment Amount ($)
            </span>
            <input
              type="number"
              min={0}
              step={50}
              value={(params.payment_amount as number) ?? ""}
              onChange={(e) =>
                updateParam("payment_amount", Number(e.target.value))
              }
              className="mt-1 block w-full rounded-lg border border-gray-200 bg-white px-3 py-2 text-sm text-navy placeholder:text-gray-400 focus:border-electric-blue focus:outline-none focus:ring-1 focus:ring-electric-blue"
              placeholder="e.g. 500"
              aria-label="Payment amount in dollars"
            />
          </label>
        </div>
      );

    case "open_account":
      return (
        <div className="space-y-3">
          <label className="block">
            <span className="text-xs font-medium text-gray-600">
              Account Type
            </span>
            <select
              value={(params.account_type as string) ?? ""}
              onChange={(e) => updateParam("account_type", e.target.value)}
              className="mt-1 block w-full rounded-lg border border-gray-200 bg-white px-3 py-2 text-sm text-navy focus:border-electric-blue focus:outline-none focus:ring-1 focus:ring-electric-blue"
              aria-label="New account type"
            >
              <option value="">Select type...</option>
              <option value="credit_card">Credit Card</option>
              <option value="installment_loan">Installment Loan</option>
              <option value="secured_card">Secured Card</option>
            </select>
          </label>
          <label className="block">
            <span className="text-xs font-medium text-gray-600">
              Credit Limit ($)
            </span>
            <input
              type="number"
              min={0}
              step={100}
              value={(params.credit_limit as number) ?? ""}
              onChange={(e) =>
                updateParam("credit_limit", Number(e.target.value))
              }
              className="mt-1 block w-full rounded-lg border border-gray-200 bg-white px-3 py-2 text-sm text-navy placeholder:text-gray-400 focus:border-electric-blue focus:outline-none focus:ring-1 focus:ring-electric-blue"
              placeholder="e.g. 1000"
              aria-label="Credit limit in dollars"
            />
          </label>
        </div>
      );

    case "close_account":
      return (
        <p className="text-xs text-gray-500">
          Select accounts below to simulate closing them.
        </p>
      );

    case "dispute_item":
      return (
        <label className="block">
          <span className="text-xs font-medium text-gray-600">
            Item Description
          </span>
          <input
            type="text"
            value={(params.item_description as string) ?? ""}
            onChange={(e) => updateParam("item_description", e.target.value)}
            className="mt-1 block w-full rounded-lg border border-gray-200 bg-white px-3 py-2 text-sm text-navy placeholder:text-gray-400 focus:border-electric-blue focus:outline-none focus:ring-1 focus:ring-electric-blue"
            placeholder="e.g. Late payment on Chase card"
            aria-label="Item to dispute"
          />
        </label>
      );

    case "become_authorized_user":
      return (
        <label className="block">
          <span className="text-xs font-medium text-gray-600">
            Account Credit Limit ($)
          </span>
          <input
            type="number"
            min={0}
            step={100}
            value={(params.credit_limit as number) ?? ""}
            onChange={(e) =>
              updateParam("credit_limit", Number(e.target.value))
            }
            className="mt-1 block w-full rounded-lg border border-gray-200 bg-white px-3 py-2 text-sm text-navy placeholder:text-gray-400 focus:border-electric-blue focus:outline-none focus:ring-1 focus:ring-electric-blue"
            placeholder="e.g. 5000"
            aria-label="Account credit limit"
          />
        </label>
      );

    case "request_credit_limit_increase":
      return (
        <label className="block">
          <span className="text-xs font-medium text-gray-600">
            Requested New Limit ($)
          </span>
          <input
            type="number"
            min={0}
            step={500}
            value={(params.new_limit as number) ?? ""}
            onChange={(e) =>
              updateParam("new_limit", Number(e.target.value))
            }
            className="mt-1 block w-full rounded-lg border border-gray-200 bg-white px-3 py-2 text-sm text-navy placeholder:text-gray-400 focus:border-electric-blue focus:outline-none focus:ring-1 focus:ring-electric-blue"
            placeholder="e.g. 10000"
            aria-label="Requested new credit limit"
          />
        </label>
      );

    default:
      return null;
  }
}
