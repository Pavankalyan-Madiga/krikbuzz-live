import { useLocation } from "react-router-dom";
import { LogOut, Menu, Search } from "lucide-react";
import { useAuth } from "../../auth/context/AuthContext";

const titles = {
  "/": ["Match centre", "Your live cricket command centre"],
  "/matches": ["Live matches", "Every fixture. Every moment."],
  "/predictions": ["Predictions", "Make your call before the over ends."],
  "/leaderboard": ["Leaderboard", "The fans leading the game."],
  "/chat": ["Fan chat", "Connect with cricket fans."],
  "/ai-assistant": ["Match AI", "Your intelligent cricket assistant."],
  "/players": ["Players", "Explore teams, player profiles and playing roles."]
};

function Topbar({ onMenuClick }) {
  const { user, logout } = useAuth();
  const location = useLocation();

  const [title, subtitle] = titles[location.pathname] || [
    "Krikbuzz",
    "Your cricket match centre"
  ];

  const initials = (user?.full_name || "Fan")
    .split(" ")
    .map((part) => part[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();

  return (
    <header className="app-topbar sticky top-0 z-30 flex h-[76px] w-full min-w-0 items-center justify-between gap-3 border-b border-app px-3 sm:px-6 lg:px-8">

      <div className="flex min-w-0 flex-1 items-center gap-3">
        <button
          onClick={onMenuClick}
          className="shrink-0 rounded-xl p-2 text-muted transition hover:bg-[var(--surface-raised)] hover:text-primary lg:hidden"
          aria-label="Open navigation"
        >
          <Menu size={21} />
        </button>

        <div className="min-w-0">
          <h1 className="truncate text-[15px] font-bold text-primary sm:text-base">
            {title}
          </h1>

          <p className="hidden truncate text-[11px] text-muted sm:block">
            {subtitle}
          </p>
        </div>
      </div>

      <div className="flex shrink-0 items-center gap-2 sm:gap-3">
        <div className="hidden items-center gap-2 rounded-xl border border-app bg-[var(--surface)] px-3 py-2 text-xs text-subtle xl:flex">
          <Search size={14} className="text-[#38bdf8]" />
          <span>Live match centre</span>
        </div>

        <div className="hidden h-8 w-px bg-[var(--border)] sm:block" />

        <div className="flex items-center gap-2 sm:gap-2.5">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full border border-[#087bff]/30 bg-[#087bff]/15 text-xs font-black text-[#60a5fa]">
            {initials}
          </div>

          <div className="hidden max-w-[130px] sm:block">
            <p className="truncate text-xs font-bold text-primary">
              {user?.full_name || "Cricket Fan"}
            </p>

            <p className="text-[10px] capitalize text-muted">
              {user?.role || "Fan"}
            </p>
          </div>
        </div>

        <button
          onClick={logout}
          title="Logout"
          aria-label="Logout"
          className="shrink-0 rounded-xl p-2.5 text-muted transition hover:bg-[#ef3038]/10 hover:text-[#ef3038]"
        >
          <LogOut size={17} />
        </button>
      </div>
    </header>
  );
}

export default Topbar;
