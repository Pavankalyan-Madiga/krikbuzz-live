
import { Search, Filter, X } from "lucide-react";

function PlayerFilters({
  search,
  setSearch,
  selectedTeam,
  setSelectedTeam,
  selectedRole,
  setSelectedRole,
  teams = [],
  roles = [],
}) {
  const clearFilters = () => {
    setSearch("");
    setSelectedTeam("all");
    setSelectedRole("all");
  };

  const hasFilters =
    search.trim() !== "" ||
    selectedTeam !== "all" ||
    selectedRole !== "all";

  return (
    <div className="surface rounded-2xl border border-app p-4">
      <div className="mb-4 flex items-center gap-2">
        <Filter size={18} className="text-emerald-500" />
        <h2 className="font-semibold text-app">Find Players</h2>
      </div>

      <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
        <div className="relative">
          <Search
            size={18}
            className="absolute left-3 top-1/2 -translate-y-1/2 text-muted"
          />

          <input
            type="text"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search player name..."
            className="w-full rounded-xl border border-app bg-transparent py-3 pl-10 pr-3 text-sm text-app outline-none transition focus:border-emerald-500"
          />
        </div>

        <select
          value={selectedTeam}
          onChange={(event) => setSelectedTeam(event.target.value)}
          className="w-full rounded-xl border border-app bg-transparent px-3 py-3 text-sm text-app outline-none focus:border-emerald-500"
        >
          <option value="all">All Teams</option>

          {teams.map((team) => (
            <option key={team.id} value={team.id}>
              {team.name}
            </option>
          ))}
        </select>

        <select
          value={selectedRole}
          onChange={(event) => setSelectedRole(event.target.value)}
          className="w-full rounded-xl border border-app bg-transparent px-3 py-3 text-sm text-app outline-none focus:border-emerald-500"
        >
          <option value="all">All Roles</option>

          {roles.map((role) => (
            <option key={role} value={role}>
              {role}
            </option>
          ))}
        </select>
      </div>

      {hasFilters && (
        <button
          type="button"
          onClick={clearFilters}
          className="mt-3 inline-flex items-center gap-1.5 text-xs font-medium text-emerald-500 hover:text-emerald-400"
        >
          <X size={14} />
          Clear filters
        </button>
      )}
    </div>
  );
}

export default PlayerFilters;
