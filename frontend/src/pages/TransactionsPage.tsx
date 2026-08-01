import TransactionsPanel from "../components/TransactionsPanel";

export default function TransactionsPage() {
  return (
    <div className="flex flex-col gap-8">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Transactions</h1>
        <p className="text-sm text-slate-500 mt-1">Move money and view your activity</p>
      </div>
      <TransactionsPanel />
    </div>
  );
}
