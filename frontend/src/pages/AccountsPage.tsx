import AccountsPanel from "../components/AccountsPanel";

export default function AccountsPage() {
  return (
    <div className="flex flex-col gap-8">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Accounts</h1>
        <p className="text-sm text-slate-500 mt-1">Balances across all your BankCo accounts</p>
      </div>
      <AccountsPanel />
    </div>
  );
}
