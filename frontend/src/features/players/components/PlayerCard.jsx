
import { UserRound, Eye, Hash } from "lucide-react";

function PlayerCard({ player, team, onViewDetails }) {
  return (
    <div className="surface group overflow-hidden rounded-2xl border border-app transition duration-200 hover:-translate-y-1 hover:border-emerald-500/40">
      <div className="flex items-start justify-between p-5">
        <div className="flex min-w-0 items-center gap-3">
          <div className="flex h-12 w-12 shrink-0 items-center justify-center overflow-hidden rounded-xl bg-emerald-500/10">
            {team?.logo_url ? (
              <img
                src={team.logo_url}
                alt={`${team.name} logo`}
                className="h-full w-full object-contain p-1"
              />
            ) : (
              <UserRound className="h-6 w-6 text-emerald-500" />
            )}
          </div>

          <div className="min-w-0">
            <h3 className="truncate font-semibold text-app">
              {player.full_name}
            </h3>

            <p className="mt-1 truncate text-xs text-muted">
              {team?.name || "Team not available"}
            </p>
          </div>
        </div>

        {player.jersey_number !== null &&
          player.jersey_number !== undefined && (
            <div className="flex shrink-0 items-center gap-1 rounded-lg bg-app-secondary px-2.5 py-1.5 text-xs font-semibold text-app">
              <Hash size={13} />
              {player.jersey_number}
            </div>
          )}
      </div>

      <div className="px-5 pb-4">
        <span className="inline-flex rounded-full bg-emerald-500/10 px-3 py-1 text-xs font-medium capitalize text-emerald-500">
          {player.role}
        </span>

        <div className="mt-4 space-y-2 border-t border-app pt-4">
          <div className="flex justify-between gap-3 text-sm">
            <span className="text-muted">Batting</span>
            <span className="text-right text-app">
              {player.batting_style || "Not specified"}
            </span>
          </div>

          <div className="flex justify-between gap-3 text-sm">
            <span className="text-muted">Bowling</span>
            <span className="text-right text-app">
              {player.bowling_style || "Not specified"}
            </span>
          </div>
        </div>
      </div>

      <div className="border-t border-app px-5 py-3">
        <button
          type="button"
          onClick={() => onViewDetails(player)}
          className="flex w-full items-center justify-center gap-2 rounded-xl py-2 text-sm font-semibold text-emerald-500 transition hover:bg-emerald-500/10"
        >
          <Eye size={16} />
          View Details
        </button>
      </div>
    </div>
  );
}

export default PlayerCard;
