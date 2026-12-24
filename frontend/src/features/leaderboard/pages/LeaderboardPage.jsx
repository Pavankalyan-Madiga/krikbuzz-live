import { useCallback, useEffect, useRef, useState } from "react";

import leaderboardService from "../services/leaderboardService";
import useMatchWebSocket from "../../matches/hooks/useMatchWebSocket";

import LeaderboardHeader from "../components/LeaderboardHeader";
import LeaderboardStats from "../components/LeaderboardStats";
import LeaderboardTable from "../components/LeaderboardTable";
import AppLoader from "../../../components/AppLoader";

function LeaderboardPage() {
  const [matches, setMatches] = useState([]);
  const [selectedMatchId, setSelectedMatchId] = useState("");
  const [leaderboard, setLeaderboard] = useState([]);

  const [loadingMatches, setLoadingMatches] = useState(true);
  const [loadingLeaderboard, setLoadingLeaderboard] = useState(false);

  const [error, setError] = useState("");

  const currentUserId = localStorage.getItem("user_id");

  const requestIdRef = useRef(0);
  const selectedMatchIdRef = useRef("");

  const fetchLeaderboard = useCallback(
    async (matchId, background = false) => {
      if (!matchId) {
        setLeaderboard([]);
        setLoadingLeaderboard(false);
        return;
      }

      const requestId = ++requestIdRef.current;

      try {
        if (!background) {
          setLoadingLeaderboard(true);
        }

        setError("");

        const data =
          await leaderboardService.getMatchLeaderboard(matchId);

        if (requestId !== requestIdRef.current) {
          return;
        }

        if (selectedMatchIdRef.current !== matchId) {
          return;
        }

        setLeaderboard(
          Array.isArray(data) ? data : []
        );

      } catch (err) {
        if (requestId !== requestIdRef.current) {
          return;
        }

        console.error("Leaderboard fetch failed:", err);

        setError(
          err.response?.data?.detail ||
          "Unable to load leaderboard."
        );

      } finally {
        if (requestId === requestIdRef.current) {
          setLoadingLeaderboard(false);
        }
      }
    },
    []
  );

  const handlePredictionSettled = useCallback(
    (payload) => {
      console.log(
        "Prediction settlement received:",
        payload
      );

      const matchId = selectedMatchIdRef.current;

      if (matchId) {
        fetchLeaderboard(matchId, true);
      }
    },
    [fetchLeaderboard]
  );

  const { connectionStatus } = useMatchWebSocket(
    selectedMatchId,
    undefined,
    undefined,
    handlePredictionSettled
  );

  useEffect(() => {
    let cancelled = false;

    async function loadMatches() {
      try {
        setLoadingMatches(true);
        setError("");

        const data = await leaderboardService.getMatches();

        if (cancelled) {
          return;
        }

        const availableMatches = data.filter(
          (match) =>
            match.id !== "e3b2d332-29fc-437e-9d5e-dd8b2ce9b674"
        );

        setMatches(availableMatches);

        const selectedMatch =
          availableMatches.find(
            (match) =>
              match.status?.toLowerCase() === "live"
          ) ||
          availableMatches[0] ||
          null;

        if (selectedMatch) {
          selectedMatchIdRef.current = selectedMatch.id;

          setSelectedMatchId(selectedMatch.id);
        } else {
          selectedMatchIdRef.current = "";

          setSelectedMatchId("");
          setLeaderboard([]);
        }

      } catch (err) {
        if (!cancelled) {
          console.error("Match loading failed:", err);

          setError(
            err.response?.data?.detail ||
            "Unable to load matches."
          );
        }

      } finally {
        if (!cancelled) {
          setLoadingMatches(false);
        }
      }
    }

    loadMatches();

    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (selectedMatchId) {
      fetchLeaderboard(selectedMatchId);
    }
  }, [selectedMatchId, fetchLeaderboard]);

  function handleMatchChange(matchId) {
    requestIdRef.current += 1;

    selectedMatchIdRef.current = matchId;

    setSelectedMatchId(matchId);
    setLeaderboard([]);
    setError("");
    setLoadingLeaderboard(Boolean(matchId));
  }

  function handleRefresh() {
    if (selectedMatchId) {
      fetchLeaderboard(selectedMatchId);
    }
  }

  if (loadingMatches) {
    return (
      <AppLoader
        message="Loading leaderboard..."
        fullScreen={false}
      />
    );
  }

  return (
    <div className="mx-auto max-w-7xl space-y-5">

      <LeaderboardHeader
        matches={matches}
        selectedMatchId={selectedMatchId}
        onMatchChange={handleMatchChange}
        loading={loadingMatches}
      />

      {error && (
        <div className="rounded-xl border border-red-500/20 bg-red-500/10 p-4 text-sm text-red-400">
          {error}
        </div>
      )}

      {matches.length === 0 ? (
        <div className="surface rounded-2xl p-10 text-center">
          <p className="text-sm text-muted">
            No matches available.
          </p>
        </div>
      ) : (
        <>
          {loadingLeaderboard && leaderboard.length === 0 ? (
            <AppLoader
              message="Loading player rankings..."
              fullScreen={false}
            />
          ) : (
            <>
              <LeaderboardStats
                leaderboard={leaderboard}
              />

              <LeaderboardTable
                leaderboard={leaderboard}
                currentUserId={currentUserId}
              />
            </>
          )}

          <div className="flex justify-end">
            <button
              onClick={handleRefresh}
              disabled={
                loadingLeaderboard ||
                !selectedMatchId
              }
              className="flex items-center gap-2 rounded-xl border border-app bg-[var(--surface)] px-4 py-2.5 text-sm font-medium text-primary transition hover:border-[var(--accent)] disabled:cursor-not-allowed disabled:opacity-50"
            >
              <span
                className={
                  loadingLeaderboard
                    ? "animate-spin"
                    : ""
                }
              >
                ↻
              </span>

              {loadingLeaderboard
                ? "Refreshing..."
                : "Refresh"}
            </button>
          </div>

          <div className="flex items-center justify-end gap-2 text-[11px] text-muted">

            <span
              className={`h-2 w-2 rounded-full ${
                connectionStatus === "connected"
                  ? "bg-emerald-400"
                  : connectionStatus === "connecting"
                    ? "bg-amber-400"
                    : "bg-red-400"
              }`}
            />

            {connectionStatus === "connected"
              ? "Live updates active"
              : connectionStatus === "connecting"
                ? "Connecting..."
                : "Reconnecting..."}

          </div>
        </>
      )}

    </div>
  );
}

export default LeaderboardPage;
