import React from "react";

function LeaderboardStats({ leaderboard }) {
  const totalPlayers = leaderboard.length;

  const totalPoints = leaderboard.reduce(
    (sum, player) => sum + player.total_points,
    0
  );

  const totalPredictions = leaderboard.reduce(
    (sum, player) => sum + player.total_predictions,
    0
  );

  const cards = [
    {
      title: "Participants",
      value: totalPlayers,
      icon: "👥"
    },
    {
      title: "Total Points",
      value: totalPoints,
      icon: "⭐"
    },
    {
      title: "Predictions Made",
      value: totalPredictions,
      icon: "🎯"
    }
  ];

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
      {cards.map((card) => (
        <div
          key={card.title}
          className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5"
        >
          <div className="flex items-center justify-between">
            <p className="text-sm text-slate-400">
              {card.title}
            </p>

            <span className="text-2xl">
              {card.icon}
            </span>
          </div>

          <p className="mt-3 text-3xl font-bold text-white">
            {card.value.toLocaleString()}
          </p>
        </div>
      ))}
    </div>
  );
}

export default LeaderboardStats;
