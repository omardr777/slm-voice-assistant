import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { HomeIcon, WalletIcon, CardIcon, ExchangeIcon, LogoutIcon, ShieldIcon } from "./icons";
import VoiceAssistant from "./VoiceAssistant";

const NAV_ITEMS = [
  { to: "/", label: "Overview", icon: HomeIcon, end: true },
  { to: "/accounts", label: "Accounts", icon: WalletIcon },
  { to: "/cards", label: "Cards", icon: CardIcon },
  { to: "/transactions", label: "Transactions", icon: ExchangeIcon },
];

export default function Layout() {
  const { email, logout } = useAuth();
  const initial = email?.[0]?.toUpperCase() ?? "?";

  return (
    <div className="min-h-screen bg-slate-100 flex">
      <aside className="w-64 shrink-0 bg-blue-950 text-blue-100 flex flex-col">
        <div className="px-6 py-6 flex items-center gap-2">
          <ShieldIcon className="w-6 h-6 text-blue-300" />
          <span className="text-lg font-semibold text-white tracking-tight">BankCo</span>
        </div>

        <nav className="flex-1 px-3 py-2 flex flex-col gap-1">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-blue-800 text-white"
                    : "text-blue-200 hover:bg-blue-900 hover:text-white"
                }`
              }
            >
              <item.icon className="w-4.5 h-4.5 shrink-0" />
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="px-4 py-4 border-t border-blue-900 flex items-center gap-3">
          <div className="w-8 h-8 rounded-full bg-blue-700 text-white text-sm font-semibold flex items-center justify-center shrink-0">
            {initial}
          </div>
          <div className="min-w-0 flex-1">
            <p className="text-xs text-blue-300 truncate">{email}</p>
            <button
              onClick={logout}
              className="text-xs text-blue-200 hover:text-white flex items-center gap-1 mt-0.5"
            >
              <LogoutIcon className="w-3.5 h-3.5" />
              Log out
            </button>
          </div>
        </div>
      </aside>

      <main className="flex-1 overflow-y-auto">
        <div className="max-w-4xl mx-auto px-10 py-10">
          <Outlet />
        </div>
      </main>
      <VoiceAssistant />
    </div>
  );
}
