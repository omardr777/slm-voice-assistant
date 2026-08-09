import { useEffect, useState } from "react";
import * as banking from "../api/banking";
import { ApiError } from "../api/client";
import { formatCurrency } from "../lib/format";
import type { Account } from "../types";

const ACCOUNT_META: Record<Account["type"], { label: string; accent: string }> = {
  checking: { label: "Checking", accent: "bg-blue-600" },
  savings: { label: "Savings", accent: "bg-emerald-600" },
  credit: { label: "Credit", accent: "bg-amber-500" },
};

export default function AccountsPanel() {
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [statementMessage, setStatementMessage] = useState<string | null>(null);

  async function refresh() {
    try {
      setError(null);
      setAccounts(await banking.getAccounts());
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load accounts");
    }
  }

  useEffect(() => {
    refresh();
    const handleDataChanged = () => void refresh();
    window.addEventListener("bankco:data-changed", handleDataChanged);
    return () => window.removeEventListener("bankco:data-changed", handleDataChanged);
  }, []);

  async function handleStatement(accountId: number) {
    try {
      const result = await banking.requestStatement(accountId, "last_month");
      setStatementMessage(result.message);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to request statement");
    }
  }

  return (
    <div className="flex flex-col gap-4">
      {error && <p className="text-sm text-red-600">{error}</p>}
      {statementMessage && <p className="text-sm text-emerald-700">{statementMessage}</p>}

      <div className="flex flex-col gap-3">
        {accounts.map((account) => {
          const meta = ACCOUNT_META[account.type];
          return (
            <div
              key={account.id}
              className="bg-white rounded-xl border border-slate-200 shadow-sm px-6 py-5 flex items-center gap-5"
            >
              <div className={`w-1.5 self-stretch rounded-full ${meta.accent}`} />
              <div className="flex-1">
                <p className="text-xs font-medium text-slate-500 uppercase tracking-wide">
                  {meta.label}
                </p>
                <p className="text-2xl font-semibold text-slate-900 tabular-nums mt-0.5">
                  {formatCurrency(account.balance)}
                </p>
                <p className="text-xs text-slate-400 mt-1">Account #{account.id}</p>
              </div>
              <button
                onClick={() => handleStatement(account.id)}
                className="text-sm text-blue-700 font-medium hover:underline shrink-0"
              >
                Request statement
              </button>
            </div>
          );
        })}
        {accounts.length === 0 && (
          <p className="text-slate-400 text-sm text-center py-8">No accounts</p>
        )}
      </div>
    </div>
  );
}
