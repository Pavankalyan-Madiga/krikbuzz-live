
import { useCallback, useEffect, useMemo, useState } from "react";
import { AlertCircle, CheckCircle2, RefreshCw } from "lucide-react";

import { useAuth } from "../../auth/context/AuthContext";

import playersService from "../services/playersService";
import teamsService from "../services/teamsService";

import PlayersHeader from "../components/PlayersHeader";
import PlayerStats from "../components/PlayerStats";
import PlayerFilters from "../components/PlayerFilters";
import PlayerGrid from "../components/PlayerGrid";
import PlayerDetailsModal from "../components/PlayerDetailsModal";

function PlayersPage() {
  const { user } = useAuth();

  const isAdmin = user?.role?.toLowerCase() === "admin";

  const [players, setPlayers] = useState([]);
  const [teams, setTeams] = useState([]);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [search, setSearch] = useState("");
  const [selectedTeam, setSelectedTeam] = useState("all");
  const [selectedRole, setSelectedRole] = useState("all");

  const [selectedPlayer, setSelectedPlayer] = useState(null);
  const [showCreateModal, setShowCreateModal] = useState(false);

  const loadPlayersPage = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const [playersData, teamsData] = await Promise.all([
        playersService.getAllPlayers(),
        teamsService.getAllTeams(),
      ]);

      setPlayers(Array.isArray(playersData) ? playersData : []);
      setTeams(Array.isArray(teamsData) ? teamsData : []);
    } catch (requestError) {
      console.error("Failed to load players page:", requestError);

      setError(
        requestError.response?.data?.detail ||
          "Unable to load players. Please check your connection and try again."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadPlayersPage();
  }, [loadPlayersPage]);

  const roles = useMemo(() => {
    return [
      ...new Set(
        players
          .map((player) => player.role)
          .filter(Boolean)
      ),
    ].sort();
  }, [players]);

  const filteredPlayers = useMemo(() => {
    const normalizedSearch = search.trim().toLowerCase();

    return players.filter((player) => {
      const matchesSearch =
        !normalizedSearch ||
        player.full_name?.toLowerCase().includes(normalizedSearch);

      const matchesTeam =
        selectedTeam === "all" ||
        player.team_id === selectedTeam;

      const matchesRole =
        selectedRole === "all" ||
        player.role === selectedRole;

      return matchesSearch && matchesTeam && matchesRole;
    });
  }, [players, search, selectedTeam, selectedRole]);

  const handleAddPlayer = () => {
    setSuccess("");
    setShowCreateModal(true);
  };

  const handleCreatePlayer = async (playerData) => {
    setSaving(true);
    setError("");

    try {
      await playersService.createPlayer(playerData);

      setShowCreateModal(false);
      setSuccess("Player added successfully.");

      await loadPlayersPage();
    } catch (requestError) {
      console.error("Failed to create player:", requestError);
      throw requestError;
    } finally {
      setSaving(false);
    }
  };

  const handleViewDetails = (player) => {
    setSelectedPlayer(player);
  };

  const closeDetailsModal = () => {
    setSelectedPlayer(null);
  };

  const closeCreateModal = () => {
    if (!saving) {
      setShowCreateModal(false);
    }
  };

  const selectedPlayerTeam = selectedPlayer
    ? teams.find((team) => team.id === selectedPlayer.team_id)
    : null;

  return (
    <div className="mx-auto max-w-[1600px] space-y-6">
      <PlayersHeader
        onAddPlayer={handleAddPlayer}
        isAdmin={isAdmin}
      />

      {error && (
        <div className="flex items-start gap-3 rounded-xl border border-red-500/20 bg-red-500/10 p-4">
          <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-red-500" />

          <div className="flex-1">
            <p className="text-sm font-medium text-red-500">
              {error}
            </p>
          </div>

          <button
            type="button"
            onClick={loadPlayersPage}
            disabled={loading}
            className="inline-flex items-center gap-1.5 text-sm font-semibold text-red-500 hover:text-red-400 disabled:opacity-50"
          >
            <RefreshCw size={15} />
            Retry
          </button>
        </div>
      )}

      {success && (
        <div className="flex items-center justify-between gap-3 rounded-xl border border-emerald-500/20 bg-emerald-500/10 p-4">
          <div className="flex items-center gap-2">
            <CheckCircle2 className="h-5 w-5 text-emerald-500" />
            <p className="text-sm font-medium text-emerald-500">
              {success}
            </p>
          </div>

          <button
            type="button"
            onClick={() => setSuccess("")}
            className="text-xs font-semibold text-emerald-500 hover:text-emerald-400"
          >
            Dismiss
          </button>
        </div>
      )}

      <PlayerStats
        players={players}
        teams={teams}
      />

      <PlayerFilters
        search={search}
        setSearch={setSearch}
        selectedTeam={selectedTeam}
        setSelectedTeam={setSelectedTeam}
        selectedRole={selectedRole}
        setSelectedRole={setSelectedRole}
        teams={teams}
        roles={roles}
      />

      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-lg font-bold text-app">
            Player Directory
          </h2>

          <p className="mt-1 text-sm text-muted">
            Showing {filteredPlayers.length} of {players.length} players
          </p>
        </div>

        <button
          type="button"
          onClick={loadPlayersPage}
          disabled={loading}
          className="inline-flex items-center justify-center gap-2 self-start rounded-xl border border-app px-4 py-2 text-sm font-medium text-app transition hover:bg-app-secondary disabled:opacity-50 sm:self-auto"
        >
          <RefreshCw
            size={15}
            className={loading ? "animate-spin" : ""}
          />
          Refresh
        </button>
      </div>

      <PlayerGrid
        players={filteredPlayers}
        teams={teams}
        onViewDetails={handleViewDetails}
        loading={loading}
      />

      {selectedPlayer && (
        <PlayerDetailsModal
          player={selectedPlayer}
          team={selectedPlayerTeam}
          onClose={closeDetailsModal}
        />
      )}

      {showCreateModal && (
        <PlayerDetailsModal
          isCreate
          teams={teams}
          onClose={closeCreateModal}
          onSubmit={handleCreatePlayer}
          saving={saving}
        />
      )}
    </div>
  );
}

export default PlayersPage;
