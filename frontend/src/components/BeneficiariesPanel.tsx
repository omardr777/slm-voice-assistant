import { useEffect, useState, type FormEvent } from "react";
import * as beneficiariesApi from "../api/beneficiaries";
import { ApiError } from "../api/client";
import type { Beneficiary } from "../types";

interface Props {
  onChange?: (beneficiaries: Beneficiary[]) => void;
}

export default function BeneficiariesPanel({ onChange }: Props) {
  const [beneficiaries, setBeneficiaries] = useState<Beneficiary[]>([]);
  const [email, setEmail] = useState("");
  const [nickname, setNickname] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function refresh() {
    try {
      setError(null);
      const list = await beneficiariesApi.getBeneficiaries();
      setBeneficiaries(list);
      onChange?.(list);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load beneficiaries");
    }
  }

  useEffect(() => {
    refresh();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function handleAdd(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await beneficiariesApi.addBeneficiary(email, nickname || undefined);
      setEmail("");
      setNickname("");
      await refresh();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to add beneficiary");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleRemove(id: number) {
    try {
      await beneficiariesApi.removeBeneficiary(id);
      await refresh();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to remove beneficiary");
    }
  }

  return (
    <div className="bg-white rounded-lg shadow-sm border border-slate-200 p-6">
      <h2 className="text-sm font-semibold text-slate-900 mb-4">Beneficiaries</h2>

      <form onSubmit={handleAdd} className="flex flex-wrap items-end gap-3 text-sm mb-4">
        <label className="flex flex-col gap-1">
          <span className="text-slate-500 text-xs">BankCo email</span>
          <input
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="friend@bankco.io"
            className="border border-slate-300 rounded px-2 py-1.5 w-56"
          />
        </label>
        <label className="flex flex-col gap-1">
          <span className="text-slate-500 text-xs">Nickname (optional)</span>
          <input
            value={nickname}
            onChange={(e) => setNickname(e.target.value)}
            className="border border-slate-300 rounded px-2 py-1.5 w-40"
          />
        </label>
        <button
          type="submit"
          disabled={submitting}
          className="bg-blue-700 hover:bg-blue-800 text-white rounded px-4 py-1.5 font-medium disabled:opacity-50"
        >
          Add
        </button>
      </form>

      {error && <p className="text-sm text-red-600 mb-3">{error}</p>}

      <ul className="flex flex-col gap-2">
        {beneficiaries.map((b) => (
          <li
            key={b.id}
            className="flex items-center justify-between text-sm border border-slate-100 rounded px-3 py-2"
          >
            <span>
              {b.nickname ? (
                <>
                  <span className="font-medium text-slate-900">{b.nickname}</span>{" "}
                  <span className="text-slate-400">({b.email})</span>
                </>
              ) : (
                b.email
              )}
            </span>
            <button
              onClick={() => handleRemove(b.id)}
              className="text-red-600 underline text-xs"
            >
              Remove
            </button>
          </li>
        ))}
        {beneficiaries.length === 0 && (
          <p className="text-slate-400 text-sm">No beneficiaries added yet</p>
        )}
      </ul>
    </div>
  );
}
