import { useEffect, useState } from "react";
import * as banking from "../api/banking";
import { ApiError } from "../api/client";
import type { Card, Message } from "../types";

const GRADIENTS: Record<Card["type"], string> = {
  credit: "from-blue-700 via-blue-900 to-slate-950",
  debit: "from-slate-600 via-slate-800 to-slate-950",
};

const STATUS_STYLES: Record<Card["status"], string> = {
  active: "bg-white/15 text-white",
  inactive: "bg-white/15 text-white",
  cancelled: "bg-black/30 text-white",
};

function CardVisual({ card }: { card: Card }) {
  const cancelled = card.status === "cancelled";
  return (
    <div
      className={`relative aspect-[1.586/1] w-full rounded-2xl p-5 flex flex-col justify-between text-white shadow-lg bg-gradient-to-br ${GRADIENTS[card.type]} ${
        cancelled ? "grayscale opacity-60" : ""
      }`}
    >
      <div className="flex items-start justify-between">
        <span className="text-sm font-semibold tracking-wide">BankCo</span>
        <span className={`px-2 py-0.5 rounded text-[10px] uppercase tracking-wide ${STATUS_STYLES[card.status]}`}>
          {card.status}
        </span>
      </div>

      <div className="h-8 w-11 rounded-md bg-gradient-to-br from-yellow-200 to-yellow-500 opacity-90" />

      <div>
        <p className="text-lg tracking-[0.2em] font-mono mb-3">•••• •••• •••• {card.last_four}</p>
        <p className="text-xs uppercase tracking-wide text-white/70 capitalize">{card.type} card</p>
      </div>
    </div>
  );
}

export default function CardsPanel() {
  const [cards, setCards] = useState<Card[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [busyCardId, setBusyCardId] = useState<number | null>(null);

  async function refresh() {
    try {
      setError(null);
      setCards(await banking.getCards());
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load cards");
    }
  }

  useEffect(() => {
    refresh();
  }, []);

  async function runAction(cardId: number, action: () => Promise<Card | Message>) {
    setBusyCardId(cardId);
    setError(null);
    setMessage(null);
    try {
      const result = await action();
      if ("message" in result) setMessage(result.message);
      await refresh();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Action failed");
    } finally {
      setBusyCardId(null);
    }
  }

  return (
    <div className="flex flex-col gap-4">
      {error && <p className="text-sm text-red-600">{error}</p>}
      {message && <p className="text-sm text-green-600">{message}</p>}

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
        {cards.map((card) => {
          const busy = busyCardId === card.id;
          return (
            <div key={card.id} className="flex flex-col gap-3">
              <CardVisual card={card} />
              <div className="flex flex-wrap gap-3 text-xs px-1">
                {card.status !== "cancelled" && (
                  <button
                    disabled={busy}
                    onClick={() => {
                      if (confirm(`Cancel ${card.type} card ending in ${card.last_four}?`)) {
                        runAction(card.id, () => banking.cancelCard(card.id));
                      }
                    }}
                    className="text-red-600 underline disabled:opacity-50"
                  >
                    Cancel
                  </button>
                )}
                {card.status === "inactive" && (
                  <button
                    disabled={busy}
                    onClick={() => runAction(card.id, () => banking.activateCard(card.id))}
                    className="text-green-700 underline disabled:opacity-50"
                  >
                    Activate
                  </button>
                )}
                {card.status !== "cancelled" && (
                  <>
                    <button
                      disabled={busy}
                      onClick={() => runAction(card.id, () => banking.replaceCard(card.id))}
                      className="text-slate-600 underline disabled:opacity-50"
                    >
                      Replace
                    </button>
                    <button
                      disabled={busy}
                      onClick={() => runAction(card.id, () => banking.resetPin(card.id))}
                      className="text-slate-600 underline disabled:opacity-50"
                    >
                      Reset PIN
                    </button>
                    <button
                      disabled={busy}
                      onClick={() => {
                        if (confirm("Report fraud on this card? This will freeze it.")) {
                          runAction(card.id, () => banking.reportFraud(card.id));
                        }
                      }}
                      className="text-red-600 underline disabled:opacity-50"
                    >
                      Report fraud
                    </button>
                  </>
                )}
              </div>
            </div>
          );
        })}
        {cards.length === 0 && <p className="text-slate-400 text-sm">No cards</p>}
      </div>
    </div>
  );
}
