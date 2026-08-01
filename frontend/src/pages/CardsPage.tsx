import CardsPanel from "../components/CardsPanel";

export default function CardsPage() {
  return (
    <div className="flex flex-col gap-8">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Cards</h1>
        <p className="text-sm text-slate-500 mt-1">Manage your debit and credit cards</p>
      </div>
      <CardsPanel />
    </div>
  );
}
