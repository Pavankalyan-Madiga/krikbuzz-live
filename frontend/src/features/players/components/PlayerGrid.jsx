
import { Users } from "lucide-react";
import PlayerCard from "./PlayerCard";

function PlayerGrid({
  players = [],
  teams = [],
  onViewDetails,
  loading = false,
}) {
  const getTeam = (teamId) => {
    return teams.find((team) => team.id === teamId);
  };

  if (loading) {
    return (
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3">
        {[1, 2, 3, 4, 5, 6].map((item) => (
          <div
            key={item}
            className="surface h-64 animate-pulse rounded-2xl border border-app"
          />
        ))}
      </div>
    );
  }

  if (players.length === 0) {
    return (
      <div className="surface flex min-h-64 flex-col items-center justify-center rounded-2xl border border-app p-8 text-center">
        <div className="rounded-2xl bg-emerald-500/10 p-4">
          <Users className="h-8 w-8 text-emerald-500" />
        </div>

        <h3 className="mt-4 text-lg font-semibold text-app">
          No players found
        </h3>

        <p className="mt-2 max-w-sm text-sm text-muted">
          No players match your search or selected filters.
          Try changing the filters.
        </p>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3">
      {players.map((player) => (
        <PlayerCard
          key={player.id}
          player={player}
          team={getTeam(player.team_id)}
          onViewDetails={onViewDetails}
        />
      ))}
    </div>
  );
}

export default PlayerGrid;
