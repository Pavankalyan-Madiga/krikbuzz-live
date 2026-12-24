import React from "react";

function LeaderboardTable({
  leaderboard = [],
  currentUserId
}) {
  function getRankStyle(rank) {
    if (rank === 1) {
      return "bg-amber-500/15 text-amber-400";
    }

    if (rank === 2) {
      return "bg-slate-400/15 text-slate-300";
    }

    if (rank === 3) {
      return "bg-orange-500/15 text-orange-400";
    }

    return "bg-slate-800 text-slate-300";
  }

  function getAccuracy(player) {
    if (!player.total_predictions) {
      return 0;
    }

    return Math.round(
      (player.correct_predictions / player.total_predictions) * 100
    );
  }

  const sortedLeaderboard = [...leaderboard].sort((a, b) => {
    if (b.total_points !== a.total_points) {
      return b.total_points - a.total_points;
    }

    return b.correct_predictions - a.correct_predictions;
  });

  return (
    <div className="overflow-hidden rounded-2xl border border-slate-800 bg-slate-900/70">

      <div className="border-b border-slate-800 p-5">
        <h2 className="text-lg font-bold text-white">
          Player Rankings
        </h2>

        <p className="mt-1 text-sm text-slate-400">
          Rankings based on total prediction points.
        </p>
      </div>

      {sortedLeaderboard.length === 0 ? (
        <div className="p-10 text-center">
          <p className="text-3xl">🏏</p>

          <h3 className="mt-3 font-semibold text-white">
            No rankings available
          </h3>

          <p className="mt-2 text-sm text-slate-400">
            Rankings will appear after predictions are settled.
          </p>
        </div>
      ) : (
        <div className="overflow-x-auto">

          <table className="w-full min-w-[650px] text-left">

            <thead className="bg-slate-950/60 text-xs uppercase tracking-wider text-slate-400">
              <tr>
                <th className="px-5 py-4">Rank</th>
                <th className="px-5 py-4">Player</th>
                <th className="px-5 py-4 text-center">Points</th>
                <th className="px-5 py-4 text-center">Correct</th>
                <th className="px-5 py-4 text-center">Predictions</th>
                <th className="px-5 py-4 text-center">Accuracy</th>
              </tr>
            </thead>

            <tbody className="divide-y divide-slate-800">

              {sortedLeaderboard.map((player, index) => {
                const rank = index + 1;

                const isCurrentUser =
                  String(player.user_id) === String(currentUserId);

                const playerName =
                  player.full_name || "Unknown Player";

                return (
                  <tr
                    key={player.user_id}
                    className={
                      isCurrentUser
                        ? "bg-amber-500/5"
                        : "hover:bg-slate-800/40"
                    }
                  >

                    <td className="px-5 py-4">
                      <span
                        className={`inline-flex h-9 w-9 items-center justify-center rounded-xl text-sm font-bold ${getRankStyle(rank)}`}
                      >
                        {rank}
                      </span>
                    </td>

                    <td className="px-5 py-4">
                      <div className="flex items-center gap-3">

                        <div className="flex h-10 w-10 items-center justify-center rounded-full bg-slate-800 font-bold text-white">
                          {playerName.charAt(0).toUpperCase()}
                        </div>

                        <div>
                          <p className="font-semibold text-white">
                            {playerName}
                          </p>

                          {isCurrentUser && (
                            <span className="text-xs font-semibold text-amber-400">
                              You
                            </span>
                          )}
                        </div>

                      </div>
                    </td>

                    <td className="px-5 py-4 text-center">
                      <span className="font-bold text-amber-400">
                        {player.total_points ?? 0}
                      </span>
                    </td>

                    <td className="px-5 py-4 text-center text-slate-300">
                      {player.correct_predictions ?? 0}
                    </td>

                    <td className="px-5 py-4 text-center text-slate-300">
                      {player.total_predictions ?? 0}
                    </td>

                    <td className="px-5 py-4 text-center text-slate-300">
                      {getAccuracy(player)}%
                    </td>

                  </tr>
                );
              })}

            </tbody>

          </table>

        </div>
      )}

    </div>
  );
}

export default LeaderboardTable;
