import { Activity, Radio } from "lucide-react";

export default function MatchContextCard({ matches, selectedMatchId, onChange }) {
  const selectedMatch = matches.find(
    (match) => String(match.id) === String(selectedMatchId)
  );

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
      <div className="mb-3 flex items-center justify-between">
        <div className="flex items-center gap-2 text-sm font-semibold text-slate-800 dark:text-white">
          <Activity size={17} className="text-emerald-500" />
          Match context
        </div>
        <Radio size={16} className="text-emerald-500" />
      </div>

      <select
        value={selectedMatchId || ""}
        onChange={(event) => onChange(event.target.value)}
        className="mb-3 w-full rounded-xl border border-slate-200 bg-transparent px-3 py-2 text-sm text-slate-700 outline-none dark:border-slate-700 dark:text-white"
      >
        <option value="">General cricket questions</option>
        {matches.map((match) => (
          <option key={match.id} value={match.id}>
            {match.home_team_name || "Home"} vs {match.away_team_name || "Away"}
          </option>
        ))}
      </select>

      {selectedMatch ? (
        <div className="space-y-2 text-sm">
          <div className="flex justify-between gap-3">
            <span className="text-slate-500">Teams</span>
            <span className="text-right font-medium text-slate-800 dark:text-white">
              {selectedMatch.home_team_name} vs {selectedMatch.away_team_name}
            </span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-500">Match type</span>
            <span className="text-slate-700 dark:text-slate-300">
              {selectedMatch.match_type}
            </span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-500">Status</span>
            <span className="capitalize text-emerald-500">
              {selectedMatch.status}
            </span>
          </div>
          <div className="border-t border-slate-100 pt-2 text-xs text-slate-400 dark:border-slate-800">
            AI answers can use this match's database context.
          </div>
        </div>
      ) : (
        <p className="text-xs leading-6 text-slate-500">
          Select a match to enable match-specific questions, or leave it blank
          for general cricket conversations.
        </p>
      )}
    </div>
  );
}
