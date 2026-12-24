import { useCallback, useEffect, useRef, useState } from "react";
import {
  Activity,
  MapPin,
  Radio,
  RefreshCw
} from "lucide-react";

import matchesService from "../services/matchesService";
import scoreboardService from "../services/scoreboardService";
import commentaryService from "../../commentary/services/commentaryService";

import useMatchWebSocket from "../hooks/useMatchWebSocket";

import LiveMatchCard from "../components/LiveMatchCard";
import RecentDeliveries from "../components/RecentDeliveries";
import LiveCommentary from "../../commentary/components/LiveCommentary";
import AppLoader from "../../../components/AppLoader";

const DEMO_MATCH_ID = "e3b2d332-29fc-437e-9d5e-dd8b2ce9b674";

function LiveMatchesPage() {
  const [matches, setMatches] = useState([]);
  const [selectedMatch, setSelectedMatch] = useState(null);

  const [scoreboard, setScoreboard] = useState(null);
  const [commentary, setCommentary] = useState([]);

  const [loadingMatches, setLoadingMatches] = useState(true);
  const [loadingScoreboard, setLoadingScoreboard] = useState(false);

  const [error, setError] = useState("");

  const scoreboardRef = useRef(null);
  const selectedMatchIdRef = useRef(null);

  // Load all matches.
  const loadMatches = useCallback(async () => {
    try {
      setLoadingMatches(true);
      setError("");

      const data = await matchesService.getAllMatches();

      setMatches(data);

      const currentMatch = data.find(
        (match) => match.id === selectedMatchIdRef.current
      );

      const demoMatch = data.find(
        (match) => match.id === DEMO_MATCH_ID
      );

      const liveMatch = data.find(
        (match) => match.status?.toLowerCase() === "live"
      );

      const selected =
        currentMatch || demoMatch || liveMatch || data[0] || null;

      selectedMatchIdRef.current = selected?.id || null;

      setSelectedMatch(selected);
    } catch (error) {
      console.error("Failed to load matches:", error);

      setError(
        error.response?.data?.detail ||
        "Unable to load matches."
      );
    } finally {
      setLoadingMatches(false);
    }
  }, []);

  useEffect(() => {
    loadMatches();
  }, [loadMatches]);

  // Load scoreboard independently.
  const loadScoreboard = useCallback(async () => {
    if (!selectedMatch) {
      return;
    }

    const matchId = selectedMatch.id;

    try {
      setLoadingScoreboard(true);

      const data = await scoreboardService.getScoreboard(matchId);

      if (selectedMatchIdRef.current !== matchId) {
        return;
      }

      scoreboardRef.current = data;
      setScoreboard(data);
      setError("");
    } catch (error) {
      console.error("Failed to load scoreboard:", error);

      if (selectedMatchIdRef.current === matchId) {
        setError(
          error.response?.data?.detail ||
          "Unable to load match scoreboard."
        );
      }
    } finally {
      if (selectedMatchIdRef.current === matchId) {
        setLoadingScoreboard(false);
      }
    }
  }, [selectedMatch]);

  // Load scoreboard and historical commentary separately.
  useEffect(() => {
    if (!selectedMatch) {
      setScoreboard(null);
      setCommentary([]);
      scoreboardRef.current = null;
      return;
    }

    let isMounted = true;

    const matchId = selectedMatch.id;

    setScoreboard(null);
    scoreboardRef.current = null;

    setCommentary([]);
    setError("");

    setLoadingScoreboard(true);

    async function fetchScoreboard() {
      try {
        const data = await scoreboardService.getScoreboard(matchId);

        if (!isMounted) {
          return;
        }

        scoreboardRef.current = data;
        setScoreboard(data);
      } catch (error) {
        console.error("Scoreboard loading failed:", error);

        if (isMounted) {
          setError(
            error.response?.data?.detail ||
            "Unable to load match scoreboard."
          );
        }
      } finally {
        if (isMounted) {
          setLoadingScoreboard(false);
        }
      }
    }

    async function fetchCommentary() {
      try {
        const data = await commentaryService.getMatchCommentary(matchId);

        if (!isMounted) {
          return;
        }

        setCommentary(Array.isArray(data) ? data : []);
      } catch (error) {
        console.error("Historical commentary loading failed:", error);
      }
    }

    fetchScoreboard();
    fetchCommentary();

    return () => {
      isMounted = false;
    };
  }, [selectedMatch]);

  // Refresh scoreboard when a new delivery arrives.
  const handleDelivery = useCallback(() => {
    loadScoreboard();
  }, [loadScoreboard]);

  // Receive new AI commentary through WebSocket.
  const handleCommentary = useCallback((payload) => {
    setCommentary((previous) => {
      const exists = previous.some(
        (item) => item.delivery_id === payload.delivery_id
      );

      if (exists) {
        return previous;
      }

      return [...previous, payload].slice(-100);
    });
  }, []);

  // WebSocket connection for selected match.
  const { connectionStatus } = useMatchWebSocket(
    selectedMatch?.id,
    handleDelivery,
    handleCommentary
  );

  // Select a match.
  function handleSelectMatch(match) {
    if (selectedMatch?.id === match.id) {
      return;
    }

    selectedMatchIdRef.current = match.id;

    setSelectedMatch(match);

    setScoreboard(null);
    scoreboardRef.current = null;

    setCommentary([]);
    setError("");
  }

  // Match categories.
  const liveMatches = matches.filter(
    (match) => match.status?.toLowerCase() === "live"
  );

  const scheduledMatches = matches.filter(
    (match) => match.status?.toLowerCase() === "scheduled"
  );

  const completedMatches = matches.filter(
    (match) => match.status?.toLowerCase() === "completed"
  );

  // Status styling.
  function getStatusStyle(status) {
    const normalizedStatus = status?.toLowerCase();

    if (normalizedStatus === "live") {
      return "bg-green-500/10 text-green-400 border-green-500/20";
    }

    if (normalizedStatus === "completed") {
      return "bg-slate-500/10 text-slate-400 border-slate-500/20";
    }

    return "bg-yellow-500/10 text-yellow-400 border-yellow-500/20";
  }

  function renderMatchList(title, matchList) {
    if (matchList.length === 0) {
      return null;
    }

    return (
      <section className="space-y-3">
        <h2 className="text-xs font-semibold text-muted">
          {title} ({matchList.length})
        </h2>

        <div className="space-y-2">
          {matchList.map((match) => {
            const isSelected = selectedMatch?.id === match.id;

            return (
              <button
                key={match.id}
                onClick={() => handleSelectMatch(match)}
                className={`w-full rounded-xl border p-4 text-left transition ${
                  isSelected
                    ? "border-[var(--accent)] bg-[var(--accent-soft)]"
                    : "border-app surface hover:border-[var(--accent)]"
                }`}
              >
                <div className="flex items-center justify-between gap-3">
                  <span
                    className={`rounded-full border px-2.5 py-1 text-[10px] font-semibold uppercase ${getStatusStyle(
                      match.status
                    )}`}
                  >
                    {match.status}
                  </span>

                  <span className="text-xs text-muted">
                    {match.match_type}
                  </span>
                </div>

                <div className="mt-4 flex items-center justify-between gap-3">
                  <div>
                    <p className="text-sm font-semibold text-primary">
                      {match.id === DEMO_MATCH_ID ? "India" : "Home Team"}
                    </p>
                    <p className="mt-1 text-xs text-muted">
                      vs {match.id === DEMO_MATCH_ID ? "Australia" : "Away Team"}
                    </p>
                  </div>

                  <Activity
                    size={18}
                    className={isSelected ? "accent-text" : "text-subtle"}
                  />
                </div>

                {match.venue && (
                  <div className="mt-4 flex items-center gap-2 text-xs text-muted">
                    <MapPin size={13} />
                    {match.venue}
                  </div>
                )}
              </button>
            );
          })}
        </div>
      </section>
    );
  }

  return (
    <div className="mx-auto max-w-7xl space-y-5">
      <section className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-bold text-primary sm:text-3xl">
          Live Matches
        </h1>

        <button
          onClick={loadMatches}
          disabled={loadingMatches}
          className="flex items-center gap-2 rounded-lg border border-app surface px-3 py-2 text-sm text-primary transition hover:border-[var(--accent)] disabled:opacity-50"
        >
          <RefreshCw
            size={15}
            className={loadingMatches ? "animate-spin" : ""}
          />
          Refresh
        </button>
      </section>

      <section className="grid grid-cols-3 gap-3">
        <div className="surface rounded-xl p-3 sm:p-4">
          <p className="text-xs text-muted">Live</p>
          <h2 className="mt-1 text-2xl font-bold text-green-400">
            {liveMatches.length}
          </h2>
        </div>

        <div className="surface rounded-xl p-3 sm:p-4">
          <p className="text-xs text-muted">Scheduled</p>
          <h2 className="mt-1 text-2xl font-bold text-yellow-400">
            {scheduledMatches.length}
          </h2>
        </div>

        <div className="surface rounded-xl p-3 sm:p-4">
          <p className="text-xs text-muted">Completed</p>
          <h2 className="mt-1 text-2xl font-bold text-primary">
            {completedMatches.length}
          </h2>
        </div>
      </section>

      {loadingMatches ? (
        <AppLoader
          message="Loading matches..."
          fullScreen={false}
        />
      ) : error && matches.length === 0 ? (
        <div className="surface rounded-xl p-6">
          <p className="text-sm text-red-400">{error}</p>
        </div>
      ) : matches.length === 0 ? (
        <div className="surface rounded-xl p-10 text-center">
          <Radio size={30} className="mx-auto text-subtle" />
          <h2 className="mt-4 font-semibold text-primary">
            No matches available
          </h2>
        </div>
      ) : (
        <div className="grid gap-5 xl:grid-cols-[300px_minmax(0,1fr)]">
          <aside className="space-y-5">
            {renderMatchList("Live matches", liveMatches)}
            {renderMatchList("Upcoming", scheduledMatches)}
            {renderMatchList("Completed", completedMatches)}
          </aside>

          <main className="min-w-0 space-y-4">
            {selectedMatch && (
              <>
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <h2 className="text-base font-bold text-primary">
                    Match details
                  </h2>

                  <div className="flex items-center gap-2 rounded-full border border-app px-3 py-2">
                    <span
                      className={`h-2 w-2 rounded-full ${
                        connectionStatus === "connected"
                          ? "animate-pulse bg-green-400"
                          : connectionStatus === "connecting"
                            ? "bg-yellow-400"
                            : "bg-red-400"
                      }`}
                    />
                    <span className="text-xs text-muted">
                      {connectionStatus === "connected"
                        ? "Live"
                        : connectionStatus === "connecting"
                          ? "Connecting"
                          : connectionStatus === "error"
                            ? "Connection error"
                            : "Reconnecting"}
                    </span>
                  </div>
                </div>

                <LiveMatchCard
                  scoreboard={scoreboard}
                  loading={loadingScoreboard}
                  error={error}
                  onRefresh={loadScoreboard}
                />

                {scoreboard && (
                  <RecentDeliveries
                    deliveries={scoreboard.recent_deliveries || []}
                  />
                )}

                <LiveCommentary commentary={commentary} />
              </>
            )}
          </main>
        </div>
      )}
    </div>
  );
}

export default LiveMatchesPage;
