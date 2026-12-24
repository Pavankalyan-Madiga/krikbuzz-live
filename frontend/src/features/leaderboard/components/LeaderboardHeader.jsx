import React from "react";

function LeaderboardHeader({
  matches = [],
  selectedMatchId,
  onMatchChange,
  loading
}) {
  return (
    <div className="flex flex-col gap-5 md:flex-row md:items-center md:justify-between">

      <div>
        <div className="mb-2 flex items-center gap-2">
          <span className="text-2xl">🏆</span>

          <span className="text-sm font-semibold uppercase tracking-wider text-amber-500">
            Competition
          </span>
        </div>

        <h1 className="text-3xl font-bold text-white">
          Leaderboard
        </h1>

        <p className="mt-2 text-sm text-slate-400">
          Track player rankings and prediction performance.
        </p>
      </div>

      <div className="w-full md:w-72">
        <label className="mb-2 block text-sm font-medium text-slate-300">
          Select match
        </label>

        <select
          value={selectedMatchId}
          onChange={(event) => onMatchChange(event.target.value)}
          disabled={loading || matches.length === 0}
          className="w-full rounded-xl border border-slate-700 bg-slate-900 px-4 py-3 text-sm text-white outline-none focus:border-amber-500"
        >
          {matches.map((match) => (
            <option key={match.id} value={match.id}>
              {match.home_team_name || "Unknown Team"} vs{" "}
              {match.away_team_name || "Unknown Team"}
            </option>
          ))}
        </select>
      </div>

    </div>
  );
}

export default LeaderboardHeader;
