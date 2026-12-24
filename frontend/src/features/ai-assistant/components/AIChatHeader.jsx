import { Sparkles, Plus, CircleDot } from "lucide-react";

export default function AIChatHeader({ onNewChat, selectedMatch }) {
  return (
    <header className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-200 px-5 py-4 dark:border-slate-800">
      <div className="flex items-center gap-3">
        <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-emerald-500/15 text-emerald-500">
          <Sparkles size={23} />
        </div>

        <div>
          <h1 className="text-lg font-bold text-slate-900 dark:text-white">
            Match AI
          </h1>
          <div className="flex items-center gap-2 text-xs text-slate-500">
            <CircleDot size={11} className="text-emerald-500" />
            AI Assistant
            {selectedMatch && (
              <span className="ml-1">
                • {selectedMatch.home_team_name} vs {selectedMatch.away_team_name}
              </span>
            )}
          </div>
        </div>
      </div>

      <button
        onClick={onNewChat}
        className="flex items-center gap-2 rounded-xl bg-emerald-500 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-emerald-600"
      >
        <Plus size={17} />
        New conversation
      </button>
    </header>
  );
}
