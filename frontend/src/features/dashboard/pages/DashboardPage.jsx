import {
  useCallback,
  useEffect,
  useRef,
  useState
} from "react";

import {
  ArrowUpRight,
  Radio,
  Target,
  Trophy,
  Activity
} from "lucide-react";

import { Link } from "react-router-dom";

import { useAuth } from "../../auth/context/AuthContext";

import matchesService from "../../matches/services/matchesService";
import scoreboardService from "../../matches/services/scoreboardService";
import commentaryService from "../../commentary/services/commentaryService";

import LiveMatchCard from "../../matches/components/LiveMatchCard";
import RecentDeliveries from "../../matches/components/RecentDeliveries";
import LiveCommentary from "../../commentary/components/LiveCommentary";

import useMatchWebSocket from "../../matches/hooks/useMatchWebSocket";

const DEMO_MATCH_ID =
  "e3b2d332-29fc-437e-9d5e-dd8b2ce9b674";

const shortcuts = [
  {
    title: "Live matches",
    path: "/matches",
    icon: Radio
  },
  {
    title: "Predictions",
    path: "/predictions",
    icon: Target
  },
  {
    title: "Leaderboard",
    path: "/leaderboard",
    icon: Trophy
  }
];

function DashboardPage() {
  const { user } = useAuth();

  const [matches, setMatches] = useState([]);
  const [selectedMatch, setSelectedMatch] = useState(null);

  const [scoreboard, setScoreboard] = useState(null);
  const [commentary, setCommentary] = useState([]);

  const [loadingMatches, setLoadingMatches] = useState(true);
  const [loadingScoreboard, setLoadingScoreboard] = useState(false);

  const [error, setError] = useState("");

  const selectedMatchIdRef = useRef(null);
  const scoreboardRef = useRef(null);

  const scoreboardRequestRef = useRef(false);
  const scoreboardRefreshPendingRef = useRef(false);
  const loadScoreboardRef = useRef(null);

  useEffect(() => {
    let active = true;

    async function loadMatches() {
      try {
        setLoadingMatches(true);

        const data = await matchesService.getAllMatches();

        if (!active) {
          return;
        }

        setMatches(data);

        const selected =
          data.find((match) => match.id === DEMO_MATCH_ID) ||
          data.find((match) => match.status === "live") ||
          data[0] ||
          null;

        selectedMatchIdRef.current = selected?.id || null;

        setSelectedMatch(selected);
      } catch (err) {
        console.error("Match loading failed:", err);

        if (active) {
          setError(
            err.response?.data?.detail ||
              "Unable to load matches."
          );
        }
      } finally {
        if (active) {
          setLoadingMatches(false);
        }
      }
    }

    loadMatches();

    return () => {
      active = false;
    };
  }, []);

  const loadScoreboard = useCallback(async () => {
    const matchId = selectedMatchIdRef.current;

    if (!matchId) {
      return;
    }

    if (scoreboardRequestRef.current) {
      scoreboardRefreshPendingRef.current = true;
      return;
    }

    scoreboardRequestRef.current = true;

    try {
      setLoadingScoreboard(true);

      const data =
        await scoreboardService.getScoreboard(matchId);

      if (selectedMatchIdRef.current === matchId) {
        scoreboardRef.current = data;
        setScoreboard(data);
        setError("");
      }
    } catch (err) {
      console.error("Scoreboard loading failed:", err);

      if (
        selectedMatchIdRef.current === matchId &&
        !scoreboardRef.current
      ) {
        setError(
          err.response?.data?.detail ||
            "Unable to load scoreboard."
        );
      }
    } finally {
      scoreboardRequestRef.current = false;

      if (selectedMatchIdRef.current === matchId) {
        setLoadingScoreboard(false);
      }

      if (scoreboardRefreshPendingRef.current) {
        scoreboardRefreshPendingRef.current = false;

        setTimeout(() => {
          loadScoreboardRef.current?.();
        }, 500);
      }
    }
  }, []);

  useEffect(() => {
    loadScoreboardRef.current = loadScoreboard;
  }, [loadScoreboard]);

  const loadHistoricalCommentary = useCallback(
    async (matchId) => {
      if (!matchId) {
        return;
      }

      try {
        const data =
          await commentaryService.getMatchCommentary(matchId);

        if (selectedMatchIdRef.current === matchId) {
          setCommentary(data);
        }
      } catch (err) {
        console.error("Commentary loading failed:", err);
      }
    },
    []
  );

  useEffect(() => {
    if (!selectedMatch?.id) {
      return;
    }

    const matchId = selectedMatch.id;

    selectedMatchIdRef.current = matchId;

    setScoreboard(null);
    scoreboardRef.current = null;
    setCommentary([]);
    setError("");

    loadScoreboard();
    loadHistoricalCommentary(matchId);
  }, [
    selectedMatch?.id,
    loadScoreboard,
    loadHistoricalCommentary
  ]);

  const handleDelivery = useCallback(() => {
    loadScoreboard();
  }, [loadScoreboard]);

  const handleCommentary = useCallback((payload) => {
    setCommentary((previous) => {
      const exists = previous.some(
        (item) =>
          item.delivery_id === payload.delivery_id
      );

      if (exists) {
        return previous;
      }

      return [...previous, payload].slice(-100);
    });
  }, []);

  const { connectionStatus } = useMatchWebSocket(
    selectedMatch?.id,
    handleDelivery,
    handleCommentary
  );

  const liveMatches = matches.filter(
    (match) => match.status === "live"
  );

  function handleMatchSelection(match) {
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

  const firstName =
    user?.full_name?.split(" ")[0] || "Cricket Fan";

  const currentInnings =
    scoreboard?.innings?.[scoreboard.innings.length - 1];

  const isConnected = connectionStatus === "connected";

  return (
    <div className="space-y-7">

      <section className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-3xl font-bold tracking-tight text-primary sm:text-4xl">
          Good morning, {firstName}.
        </h1>

        <div className="flex items-center gap-2 rounded-full border border-app px-3 py-2">
          <span
            className={`h-2 w-2 rounded-full ${
              isConnected
                ? "animate-pulse bg-emerald-500"
                : connectionStatus === "error"
                  ? "bg-red-500"
                  : "bg-amber-500"
            }`}
          />
          <span className="text-[10px] font-semibold text-muted">
            {isConnected
              ? "LIVE"
              : connectionStatus === "connecting"
                ? "CONNECTING"
                : connectionStatus === "error"
                  ? "CONNECTION ERROR"
                  : "RECONNECTING"}
          </span>
        </div>
      </section>

      {liveMatches.length > 1 && (
        <div className="flex flex-wrap gap-2">
          {liveMatches.map((match, index) => (
            <button
              key={match.id}
              onClick={() => handleMatchSelection(match)}
              className={`rounded-full border px-3 py-2 text-[11px] font-semibold transition ${
                selectedMatch?.id === match.id
                  ? "accent-soft border-transparent"
                  : "border-app text-muted hover:text-primary"
              }`}
            >
              Match {index + 1}
            </button>
          ))}
        </div>
      )}

      {loadingMatches && (
        <div className="surface animate-pulse rounded-3xl p-8">
          <div className="h-4 w-28 rounded bg-[var(--surface-raised)]" />
          <div className="mt-8 h-32 rounded-2xl bg-[var(--surface-raised)]" />
        </div>
      )}

      {!loadingMatches && error && !selectedMatch && (
        <div className="surface rounded-2xl p-6">
          <p className="font-bold text-red-500">
            Unable to load matches
          </p>

          <p className="mt-2 text-sm text-muted">
            {error}
          </p>
        </div>
      )}

      {!loadingMatches && !error && !selectedMatch && (
        <div className="surface rounded-2xl p-10 text-center">
          <Radio
            className="mx-auto mb-3 text-muted"
            size={30}
          />

          <p className="font-semibold text-primary">
            No matches available
          </p>

          <p className="mt-1 text-sm text-muted">
            When a match is added, it will appear here.
          </p>
        </div>
      )}

      {selectedMatch && (
        <>
          <LiveMatchCard
            scoreboard={scoreboard}
            loading={loadingScoreboard && !scoreboard}
            error={error}
            onRefresh={loadScoreboard}
          />

          {scoreboard && (
            <div className="dashboard-grid">
              <div className="space-y-5">
                <RecentDeliveries
                  deliveries={scoreboard.recent_deliveries || []}
                />

                <section className="surface overflow-hidden rounded-2xl p-5 sm:p-6">
                  <h3 className="mb-4 text-base font-bold text-primary">
                    Match statistics
                  </h3>

                  {currentInnings ? (
                    <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                      {[
                        {
                          label: "Runs",
                          value: currentInnings.total_runs
                        },
                        {
                          label: "Wickets",
                          value: currentInnings.wickets
                        },
                        {
                          label: "Overs",
                          value: currentInnings.overs
                        },
                        {
                          label: "Run rate",
                          value: Number(
                            currentInnings.run_rate
                          ).toFixed(2)
                        }
                      ].map((stat) => (
                        <div
                          key={stat.label}
                          className="surface-soft rounded-xl p-4"
                        >
                          <p className="text-[10px] font-bold uppercase tracking-[.12em] text-subtle">
                            {stat.label}
                          </p>

                          <p className="score-number mt-2 text-2xl font-black text-primary">
                            {stat.value}
                          </p>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="text-sm text-muted">
                      Innings statistics will appear here.
                    </p>
                  )}
                </section>
              </div>

              <LiveCommentary commentary={commentary} />
            </div>
          )}

          {!scoreboard && !loadingScoreboard && (
            <div className="surface rounded-2xl p-5 text-sm text-muted">
              Scoreboard data is not available yet.
              Use refresh to try again.
            </div>
          )}
        </>
      )}

      <section className="grid gap-3 sm:grid-cols-3">
        {shortcuts.map((item) => {
          const Icon = item.icon;

          return (
            <Link
              key={item.path}
              to={item.path}
              className="surface group flex items-center gap-4 rounded-xl p-4 transition hover:border-[var(--accent)]"
            >
              <div className="accent-soft flex h-10 w-10 shrink-0 items-center justify-center rounded-xl">
                <Icon size={19} />
              </div>

              <h3 className="text-sm font-semibold text-primary">
                {item.title}
              </h3>

              <ArrowUpRight
                size={17}
                className="ml-auto text-subtle transition group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:text-[var(--accent)]"
              />
            </Link>
          );
        })}
      </section>
    </div>
  );
}

export default DashboardPage;