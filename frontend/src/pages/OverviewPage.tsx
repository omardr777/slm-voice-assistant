import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import * as banking from "../api/banking";
import { ApiError } from "../api/client";
import { formatCurrency, formatDate } from "../lib/format";
import type { Account, Transaction } from "../types";

const ACCOUNT_LABELS: Record<Account["type"], string> = {
  checking: "Checking",
  savings: "Savings",
  credit: "Credit",
};

export default function OverviewPage() {
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const refresh = async () => {
      try {
        const [accts, txs] = await Promise.all([banking.getAccounts(), banking.getTransactions()]);
        setAccounts(accts);
        setTransactions(txs.slice(0, 5));
      } catch (err) {
        setError(err instanceof ApiError ? err.message : "Failed to load overview");
      }
    };
    refresh();
    const handleDataChanged = () => void refresh();
    window.addEventListener("bankco:data-changed", handleDataChanged);
    return () => window.removeEventListener("bankco:data-changed", handleDataChanged);
  }, []);

  const totalBalance = accounts
    .filter((a) => a.type !== "credit")
    .reduce((sum, a) => sum + a.balance, 0);

  return (
    <div className="flex flex-col gap-8">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Overview</h1>
        <p className="text-sm text-slate-500 mt-1">Your accounts at a glance</p>
      </div>

      {error && <p className="text-sm text-red-600">{error}</p>}

      <div className="bg-gradient-to-br from-blue-900 to-blue-950 rounded-2xl px-8 py-7 text-white shadow-sm">
        <p className="text-sm text-blue-200">Total balance</p>
        <p className="text-4xl font-semibold tabular-nums mt-1">{formatCurrency(totalBalance)}</p>
        <p className="text-xs text-blue-300 mt-2">Across checking &amp; savings</p>
      </div>

      <div>
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-sm font-semibold text-slate-900">Accounts</h2>
          <Link to="/accounts" className="text-xs text-blue-700 font-medium hover:underline">
            View all
          </Link>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          {accounts.map((account) => (
            <div
              key={account.id}
              className="bg-white rounded-xl border border-slate-200 px-5 py-4 shadow-sm"
            >
              <p className="text-xs font-medium text-slate-500 uppercase tracking-wide">
                {ACCOUNT_LABELS[account.type]}
              </p>
              <p className="text-xl font-semibold text-slate-900 tabular-nums mt-1">
                {formatCurrency(account.balance)}
              </p>
            </div>
          ))}
        </div>
      </div>

      <div>
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-sm font-semibold text-slate-900">Recent activity</h2>
          <Link to="/transactions" className="text-xs text-blue-700 font-medium hover:underline">
            View all
          </Link>
        </div>
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm divide-y divide-slate-100">
          {transactions.map((tx) => (
            <div key={tx.id} className="flex items-center justify-between px-5 py-3.5">
              <div>
                <p className="text-sm font-medium text-slate-900 capitalize">
                  {tx.payee ?? tx.type.replace("_", " ")}
                </p>
                <p className="text-xs text-slate-400">{formatDate(tx.created_at)}</p>
              </div>
              <p className="text-sm font-semibold text-slate-900 tabular-nums">
                {formatCurrency(tx.amount)}
              </p>
            </div>
          ))}
          {transactions.length === 0 && (
            <p className="px-5 py-6 text-center text-sm text-slate-400">No activity yet</p>
          )}
        </div>
      </div>
    </div>
  );
}
