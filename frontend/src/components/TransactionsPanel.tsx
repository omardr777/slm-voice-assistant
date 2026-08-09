import { useEffect, useState, type FormEvent } from "react";
import * as banking from "../api/banking";
import { ApiError } from "../api/client";
import BeneficiariesPanel from "./BeneficiariesPanel";
import { formatCurrency, formatDate } from "../lib/format";
import type { Account, Beneficiary, Transaction } from "../types";

type TransactionType = "transfer" | "beneficiary_transfer" | "bill_payment";

export default function TransactionsPanel() {
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [beneficiaries, setBeneficiaries] = useState<Beneficiary[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const [type, setType] = useState<TransactionType>("transfer");
  const [amount, setAmount] = useState("");
  const [fromAccountId, setFromAccountId] = useState("");
  const [toAccountId, setToAccountId] = useState("");
  const [beneficiaryId, setBeneficiaryId] = useState("");
  const [payee, setPayee] = useState("");

  async function refresh() {
    try {
      setError(null);
      const [txs, accts] = await Promise.all([banking.getTransactions(), banking.getAccounts()]);
      setTransactions(txs);
      setAccounts(accts);
      if (!fromAccountId && accts.length > 0) setFromAccountId(String(accts[0].id));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load transactions");
    }
  }

  useEffect(() => {
    refresh();
    const handleDataChanged = () => void refresh();
    window.addEventListener("bankco:data-changed", handleDataChanged);
    return () => window.removeEventListener("bankco:data-changed", handleDataChanged);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await banking.createTransaction({
        type,
        amount: parseFloat(amount),
        from_account_id: Number(fromAccountId),
        to_account_id: type === "transfer" ? Number(toAccountId) : undefined,
        beneficiary_id: type === "beneficiary_transfer" ? Number(beneficiaryId) : undefined,
        payee: type === "bill_payment" ? payee : undefined,
      });
      setAmount("");
      setPayee("");
      await refresh();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Transaction failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <div className="bg-white rounded-lg shadow-sm border border-slate-200 p-6">
        <h2 className="text-sm font-semibold text-slate-900 mb-4">New transaction</h2>
        <form onSubmit={handleSubmit} className="flex flex-wrap items-end gap-3 text-sm">
          <label className="flex flex-col gap-1">
            <span className="text-slate-500 text-xs">Type</span>
            <select
              value={type}
              onChange={(e) => setType(e.target.value as TransactionType)}
              className="border border-slate-300 rounded px-2 py-1.5"
            >
              <option value="transfer">Transfer (own accounts)</option>
              <option value="beneficiary_transfer">Send to beneficiary</option>
              <option value="bill_payment">Bill payment</option>
            </select>
          </label>

          <label className="flex flex-col gap-1">
            <span className="text-slate-500 text-xs">From</span>
            <select
              value={fromAccountId}
              onChange={(e) => setFromAccountId(e.target.value)}
              className="border border-slate-300 rounded px-2 py-1.5"
            >
              {accounts.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.type} ({formatCurrency(a.balance)})
                </option>
              ))}
            </select>
          </label>

          {type === "transfer" && (
            <label className="flex flex-col gap-1">
              <span className="text-slate-500 text-xs">To</span>
              <select
                value={toAccountId}
                onChange={(e) => setToAccountId(e.target.value)}
                required
                className="border border-slate-300 rounded px-2 py-1.5"
              >
                <option value="" disabled>
                  Select account
                </option>
                {accounts
                  .filter((a) => String(a.id) !== fromAccountId)
                  .map((a) => (
                    <option key={a.id} value={a.id}>
                      {a.type}
                    </option>
                  ))}
              </select>
            </label>
          )}

          {type === "beneficiary_transfer" && (
            <label className="flex flex-col gap-1">
              <span className="text-slate-500 text-xs">Beneficiary</span>
              <select
                value={beneficiaryId}
                onChange={(e) => setBeneficiaryId(e.target.value)}
                required
                className="border border-slate-300 rounded px-2 py-1.5"
              >
                <option value="" disabled>
                  {beneficiaries.length === 0 ? "Add a beneficiary below first" : "Select beneficiary"}
                </option>
                {beneficiaries.map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.nickname ?? b.email}
                  </option>
                ))}
              </select>
            </label>
          )}

          {type === "bill_payment" && (
            <label className="flex flex-col gap-1">
              <span className="text-slate-500 text-xs">Payee</span>
              <input
                value={payee}
                onChange={(e) => setPayee(e.target.value)}
                required
                className="border border-slate-300 rounded px-2 py-1.5"
                placeholder="e.g. Electric Co"
              />
            </label>
          )}

          <label className="flex flex-col gap-1">
            <span className="text-slate-500 text-xs">Amount</span>
            <input
              type="number"
              min="0.01"
              step="0.01"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              required
              className="border border-slate-300 rounded px-2 py-1.5 w-28"
            />
          </label>

          <button
            type="submit"
            disabled={submitting || (type === "beneficiary_transfer" && beneficiaries.length === 0)}
            className="bg-blue-700 hover:bg-blue-800 text-white rounded px-4 py-1.5 font-medium disabled:opacity-50"
          >
            {submitting ? "Sending..." : "Submit"}
          </button>
        </form>
        {error && <p className="text-sm text-red-600 mt-3">{error}</p>}
      </div>

      <BeneficiariesPanel onChange={setBeneficiaries} />

      <div className="bg-white rounded-lg shadow-sm border border-slate-200">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-slate-500 border-b border-slate-200">
              <th className="py-3 px-6 font-medium">Type</th>
              <th className="py-3 px-6 font-medium">Amount</th>
              <th className="py-3 px-6 font-medium">From</th>
              <th className="py-3 px-6 font-medium">To / Payee</th>
              <th className="py-3 px-6 font-medium">When</th>
            </tr>
          </thead>
          <tbody>
            {transactions.map((tx) => (
              <tr key={tx.id} className="border-b border-slate-100 last:border-0">
                <td className="py-3 px-6 capitalize">{tx.type.replace("_", " ")}</td>
                <td className="py-3 px-6 font-medium text-slate-900 tabular-nums">
                  {formatCurrency(tx.amount)}
                </td>
                <td className="py-3 px-6">#{tx.from_account_id}</td>
                <td className="py-3 px-6">{tx.payee ?? `#${tx.to_account_id}`}</td>
                <td className="py-3 px-6 text-slate-400">{formatDate(tx.created_at)}</td>
              </tr>
            ))}
            {transactions.length === 0 && (
              <tr>
                <td colSpan={5} className="py-8 text-center text-slate-400">
                  No transactions yet
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
