
import { Users, Plus } from "lucide-react";

function PlayersHeader({ onAddPlayer, isAdmin = false }) {
  return (
    <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <div className="flex items-center gap-2">
          <Users className="h-6 w-6 text-emerald-500" />
          <h1 className="text-2xl font-bold text-app sm:text-3xl">
            Players
          </h1>
        </div>

        <p className="mt-1 text-sm text-muted">
          Explore teams, player profiles and playing roles.
        </p>
      </div>

      {isAdmin && (
        <button
          type="button"
          onClick={onAddPlayer}
          className="inline-flex items-center justify-center gap-2 rounded-xl bg-emerald-500 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-emerald-600"
        >
          <Plus size={18} />
          Add Player
        </button>
      )}
    </div>
  );
}

export default PlayersHeader;
