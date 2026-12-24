
import { useEffect, useState } from "react";
import { X, UserRound, Hash } from "lucide-react";

const initialForm = {
  full_name: "",
  team_id: "",
  role: "Batsman",
  batting_style: "",
  bowling_style: "",
  jersey_number: "",
};

function PlayerDetailsModal({
  player = null,
  team = null,
  teams = [],
  isCreate = false,
  onClose,
  onSubmit,
  saving = false,
}) {
  const [form, setForm] = useState(initialForm);
  const [error, setError] = useState("");

  useEffect(() => {
    if (isCreate) {
      setForm({
        ...initialForm,
        team_id: teams.length > 0 ? teams[0].id : "",
      });
    }
  }, [isCreate, teams]);

  useEffect(() => {
    const handleEscape = (event) => {
      if (event.key === "Escape") {
        onClose();
      }
    };

    window.addEventListener("keydown", handleEscape);

    return () => {
      window.removeEventListener("keydown", handleEscape);
    };
  }, [onClose]);

  const updateField = (event) => {
    const { name, value } = event.target;

    setForm((previous) => ({
      ...previous,
      [name]: value,
    }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");

    if (!form.full_name.trim() || form.full_name.trim().length < 2) {
      setError("Enter a valid player name.");
      return;
    }

    if (!form.team_id) {
      setError("Select a team.");
      return;
    }

    const playerData = {
      full_name: form.full_name.trim(),
      team_id: form.team_id,
      role: form.role,
      batting_style: form.batting_style.trim() || null,
      bowling_style: form.bowling_style.trim() || null,
      jersey_number:
        form.jersey_number === ""
          ? null
          : Number(form.jersey_number),
    };

    if (
      playerData.jersey_number !== null &&
      (!Number.isInteger(playerData.jersey_number) ||
        playerData.jersey_number < 1)
    ) {
      setError("Jersey number must be a positive whole number.");
      return;
    }

    try {
      await onSubmit(playerData);
    } catch (submitError) {
      setError(
        submitError.response?.data?.detail ||
          "Unable to save player. Please try again."
      );
    }
  };

  if (!isCreate && !player) {
    return null;
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-black/60 p-4 backdrop-blur-sm"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) {
          onClose();
        }
      }}
    >
      <div className="surface my-auto w-full max-w-lg rounded-2xl border border-app shadow-2xl">
        <div className="flex items-center justify-between border-b border-app p-5">
          <div>
            <h2 className="text-lg font-bold text-app">
              {isCreate ? "Add New Player" : "Player Details"}
            </h2>

            <p className="mt-1 text-xs text-muted">
              {isCreate
                ? "Enter the player's information."
                : "Player profile information."}
            </p>
          </div>

          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-2 text-muted transition hover:bg-app-secondary hover:text-app"
            aria-label="Close modal"
          >
            <X size={20} />
          </button>
        </div>

        {isCreate ? (
          <form onSubmit={handleSubmit} className="space-y-4 p-5">
            <div>
              <label className="mb-2 block text-sm font-medium text-app">
                Player Name *
              </label>

              <input
                name="full_name"
                value={form.full_name}
                onChange={updateField}
                placeholder="Enter player name"
                maxLength={100}
                required
                className="w-full rounded-xl border border-app bg-transparent px-3 py-3 text-sm text-app outline-none focus:border-emerald-500"
              />
            </div>

            <div>
              <label className="mb-2 block text-sm font-medium text-app">
                Team *
              </label>

              <select
                name="team_id"
                value={form.team_id}
                onChange={updateField}
                required
                className="w-full rounded-xl border border-app bg-transparent px-3 py-3 text-sm text-app outline-none focus:border-emerald-500"
              >
                <option value="">Select team</option>

                {teams.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-2 block text-sm font-medium text-app">
                Playing Role *
              </label>

              <select
                name="role"
                value={form.role}
                onChange={updateField}
                required
                className="w-full rounded-xl border border-app bg-transparent px-3 py-3 text-sm text-app outline-none focus:border-emerald-500"
              >
                <option value="Batsman">Batsman</option>
                <option value="Bowler">Bowler</option>
                <option value="All-rounder">All-rounder</option>
                <option value="Wicket-keeper">Wicket-keeper</option>
              </select>
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-2 block text-sm font-medium text-app">
                  Batting Style
                </label>

                <input
                  name="batting_style"
                  value={form.batting_style}
                  onChange={updateField}
                  placeholder="e.g. Right-hand"
                  maxLength={30}
                  className="w-full rounded-xl border border-app bg-transparent px-3 py-3 text-sm text-app outline-none focus:border-emerald-500"
                />
              </div>

              <div>
                <label className="mb-2 block text-sm font-medium text-app">
                  Bowling Style
                </label>

                <input
                  name="bowling_style"
                  value={form.bowling_style}
                  onChange={updateField}
                  placeholder="e.g. Right-arm fast"
                  maxLength={50}
                  className="w-full rounded-xl border border-app bg-transparent px-3 py-3 text-sm text-app outline-none focus:border-emerald-500"
                />
              </div>
            </div>

            <div>
              <label className="mb-2 block text-sm font-medium text-app">
                Jersey Number
              </label>

              <input
                type="number"
                name="jersey_number"
                value={form.jersey_number}
                onChange={updateField}
                min="1"
                step="1"
                placeholder="Enter jersey number"
                className="w-full rounded-xl border border-app bg-transparent px-3 py-3 text-sm text-app outline-none focus:border-emerald-500"
              />
            </div>

            {error && (
              <p className="rounded-lg bg-red-500/10 p-3 text-sm text-red-500">
                {error}
              </p>
            )}

            <div className="flex justify-end gap-3 border-t border-app pt-4">
              <button
                type="button"
                onClick={onClose}
                disabled={saving}
                className="rounded-xl border border-app px-4 py-2.5 text-sm font-medium text-app hover:bg-app-secondary"
              >
                Cancel
              </button>

              <button
                type="submit"
                disabled={saving || teams.length === 0}
                className="rounded-xl bg-emerald-500 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-emerald-600 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {saving ? "Saving..." : "Save Player"}
              </button>
            </div>
          </form>
        ) : (
          <div className="p-5">
            <div className="flex items-center gap-4">
              <div className="flex h-16 w-16 items-center justify-center overflow-hidden rounded-2xl bg-emerald-500/10">
                {team?.logo_url ? (
                  <img
                    src={team.logo_url}
                    alt={`${team.name} logo`}
                    className="h-full w-full object-contain p-2"
                  />
                ) : (
                  <UserRound className="h-8 w-8 text-emerald-500" />
                )}
              </div>

              <div className="min-w-0">
                <h3 className="text-xl font-bold text-app">
                  {player.full_name}
                </h3>

                <p className="mt-1 text-sm text-muted">
                  {team?.name || "Team not available"}
                </p>

                <span className="mt-2 inline-block rounded-full bg-emerald-500/10 px-3 py-1 text-xs font-medium capitalize text-emerald-500">
                  {player.role}
                </span>
              </div>
            </div>

            <div className="mt-6 space-y-4">
              <div className="flex items-center justify-between border-b border-app pb-3">
                <span className="text-sm text-muted">Jersey Number</span>

                <span className="flex items-center gap-1 text-sm font-semibold text-app">
                  <Hash size={14} />
                  {player.jersey_number ?? "Not specified"}
                </span>
              </div>

              <div className="flex items-center justify-between border-b border-app pb-3">
                <span className="text-sm text-muted">Batting Style</span>
                <span className="text-sm font-medium text-app">
                  {player.batting_style || "Not specified"}
                </span>
              </div>

              <div className="flex items-center justify-between border-b border-app pb-3">
                <span className="text-sm text-muted">Bowling Style</span>
                <span className="text-sm font-medium text-app">
                  {player.bowling_style || "Not specified"}
                </span>
              </div>

              <div className="flex items-center justify-between">
                <span className="text-sm text-muted">Team Country</span>
                <span className="text-sm font-medium text-app">
                  {team?.country || "Not available"}
                </span>
              </div>
            </div>

            <button
              type="button"
              onClick={onClose}
              className="mt-6 w-full rounded-xl bg-emerald-500 py-3 text-sm font-semibold text-white transition hover:bg-emerald-600"
            >
              Close
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

export default PlayerDetailsModal;
