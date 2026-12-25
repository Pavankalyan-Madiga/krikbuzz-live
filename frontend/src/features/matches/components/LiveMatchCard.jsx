import { useEffect, useState } from "react";
import { MapPin, RefreshCw, Trophy } from "lucide-react";

const TEAM_CAPTAINS = {
  IND: {
    name: "Shreyas Iyer",
    image: "/images/shreyas-iyer.jpeg",
  },
  AUS: {
    name: "Mitchell Marsh",
    image:
      "https://images.icc-cricket.com/image/upload/t_player-headshot-portrait-lg-webp/prd/assets/players/13203/10094.png",
  },
};

function CaptainCard({ team, role }) {
  const shortName = String(
    team?.short_name || ""
  ).toUpperCase();

  const captain = TEAM_CAPTAINS[shortName];
  const [imageFailed, setImageFailed] = useState(false);

  useEffect(() => {
    setImageFailed(false);
  }, [captain?.image]);

  return (
    <div className="flex min-w-0 flex-col items-center text-center">
      <div className="relative flex h-28 w-24 items-center justify-center overflow-hidden rounded-2xl border border-[#087bff]/30 bg-gradient-to-b from-[#1c3155] to-[#111c38] shadow-lg shadow-blue-950/30 sm:h-36 sm:w-28 md:h-40 md:w-32">
        {captain?.image && !imageFailed ? (
          <img
            src={captain.image}
            alt={captain.name}
            loading="eager"
            className="h-full w-full object-cover object-top"
            onError={() => setImageFailed(true)}
          />
        ) : (
          <div className="flex h-full w-full flex-col items-center justify-center gap-2 bg-gradient-to-b from-[#1c3155] to-[#0b1530]">
            <div className="flex h-14 w-14 items-center justify-center rounded-full border border-[#087bff]/30 bg-[#087bff]/10 text-xl font-black text-[#38bdf8]">
              {shortName || "KB"}
            </div>

            <span className="px-2 text-center text-[9px] font-semibold text-slate-400">
              {captain?.name || "Player image unavailable"}
            </span>
          </div>
        )}

        <div className="pointer-events-none absolute inset-x-0 bottom-0 h-10 bg-gradient-to-t from-[#080d20]/50 to-transparent" />
      </div>

      <h3 className="mt-3 max-w-full truncate text-sm font-black text-white sm:text-base">
        {team?.short_name || team?.name || "TEAM"}
      </h3>

      <p className="mt-1 text-[11px] font-semibold text-slate-400">
        {captain?.name || "Captain unavailable"}
      </p>

      <span
        className={`mt-1 text-[9px] font-black tracking-[.16em] ${
          role === "BATTING"
            ? "text-[#38bdf8]"
            : "text-[#ef3038]"
        }`}
      >
        CAPTAIN · {role}
      </span>
    </div>
  );
}

function LiveMatchCard({
  scoreboard,
  loading,
  error,
  onRefresh,
}) {
  if (loading && !scoreboard) {
    return (
      <div className="surface animate-pulse rounded-3xl p-6 sm:p-8">
        <div className="h-4 w-32 rounded bg-[#1c3155]" />
        <div className="mt-8 h-48 rounded-2xl bg-[#152442]" />
      </div>
    );
  }

  if (error && !scoreboard) {
    return (
      <div className="surface rounded-2xl p-6">
        <p className="font-bold text-[#ef3038]">
          Unable to load match scoreboard
        </p>

        <p className="mt-2 text-sm text-muted">
          {error}
        </p>

        <button
          onClick={onRefresh}
          className="mt-4 rounded-xl bg-[#087bff] px-4 py-2 text-sm font-bold text-white transition hover:bg-[#0065df]"
        >
          Try again
        </button>
      </div>
    );
  }

  if (!scoreboard) {
    return null;
  }

  const innings = scoreboard.innings || [];

  const currentInnings = innings.length
    ? innings[innings.length - 1]
    : null;

  const battingTeam = currentInnings
    ? {
        id: currentInnings.batting_team_id,
        name: currentInnings.batting_team_name,
        short_name: currentInnings.batting_team_short_name,
      }
    : null;

  const bowlingTeam = currentInnings
    ? {
        id: currentInnings.bowling_team_id,
        name: currentInnings.bowling_team_name,
        short_name: currentInnings.bowling_team_short_name,
      }
    : null;

  const isLive =
    String(scoreboard.status || "").toLowerCase() === "live";

  return (
    <section className="w-full min-w-0 overflow-hidden rounded-3xl border border-[#087bff]/25 bg-gradient-to-br from-[#172b50] via-[#111f3d] to-[#0c1530] shadow-xl shadow-blue-950/20">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/10 px-5 py-4 sm:px-7">
        <div className="flex min-w-0 flex-wrap items-center gap-3">
          <span
            className={`inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-[10px] font-black tracking-wider ${
              isLive
                ? "border-[#ef3038]/30 bg-[#ef3038]/10 text-[#ff646b]"
                : "border-[#087bff]/20 bg-[#087bff]/10 text-[#60a5fa]"
            }`}
          >
            {isLive && (
              <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-[#ef3038]" />
            )}

            {String(scoreboard.status || "UPCOMING").toUpperCase()}
          </span>

          <span className="text-xs font-bold text-slate-300">
            {scoreboard.match_type || "CRICKET"}
          </span>

          <span className="flex min-w-0 items-center gap-1.5 text-xs text-slate-400">
            <MapPin size={13} className="shrink-0 text-[#38bdf8]" />
            <span className="truncate">
              {scoreboard.venue || "Venue unavailable"}
            </span>
          </span>
        </div>

        <button
          onClick={onRefresh}
          disabled={loading}
          className="inline-flex shrink-0 items-center gap-2 rounded-lg border border-white/10 px-3 py-2 text-xs font-bold text-slate-300 transition hover:border-[#087bff]/50 hover:bg-[#087bff]/10 hover:text-white disabled:opacity-50"
        >
          <RefreshCw
            size={14}
            className={loading ? "animate-spin" : ""}
          />
          Refresh score
        </button>
      </div>

      <div className="relative min-w-0 overflow-hidden px-3 py-8 sm:px-7 sm:py-10">
        <div className="pointer-events-none absolute -top-40 left-1/2 h-96 w-96 -translate-x-1/2 rounded-full bg-[#087bff]/10 blur-[100px]" />

        <div className="relative mb-8 flex min-w-0 items-center justify-center gap-2 text-[10px] font-extrabold tracking-[.2em] text-[#38bdf8]">
          <Trophy size={14} className="shrink-0" />
          MATCH CENTRE

          <span className="h-px w-7 shrink-0 bg-[#087bff]/40" />

          <span className="truncate">
            {currentInnings
              ? `INNINGS ${currentInnings.innings_number}`
              : "MATCH SUMMARY"}
          </span>
        </div>

        {currentInnings && battingTeam && bowlingTeam ? (
          <>
            <div className="relative mx-auto grid w-full min-w-0 max-w-5xl grid-cols-[minmax(0,1fr)_minmax(0,1.3fr)_minmax(0,1fr)] items-center gap-1 sm:gap-5 md:gap-8">
              <CaptainCard
                key={`${battingTeam.id}-batting`}
                team={battingTeam}
                role="BATTING"
              />

              <div className="min-w-0 text-center">
                <p className="text-[9px] font-black tracking-[.2em] text-slate-400 sm:text-[10px]">
                  INNINGS {currentInnings.innings_number}
                </p>

                <div className="my-3 flex items-center justify-center whitespace-nowrap">
                  <span className="score-number text-[42px] font-black leading-none text-white drop-shadow-[0_0_20px_rgba(8,123,255,0.3)] sm:text-[58px] md:text-[76px]">
                    {currentInnings.total_runs}
                  </span>

                  <span className="mx-0.5 text-2xl font-light text-slate-500 sm:mx-1 sm:text-4xl">
                    /
                  </span>

                  <span className="score-number text-[42px] font-black leading-none text-[#ff646b] sm:text-[58px] md:text-[76px]">
                    {currentInnings.wickets}
                  </span>
                </div>

                <div className="mx-auto inline-flex items-center justify-center gap-2 rounded-full border border-[#087bff]/40 bg-[#087bff]/15 px-3 py-1.5 shadow-lg shadow-blue-950/20 sm:px-4">
                  <span className="text-[10px] font-black text-[#60a5fa] sm:text-xs">
                    {currentInnings.overs} OVERS
                  </span>
                </div>

                <div className="mt-4 grid grid-cols-2 gap-2">
                  <div className="min-w-0 rounded-xl border border-[#087bff]/25 bg-[#0b1530]/70 p-2 sm:p-3">
                    <p className="score-number text-base font-black text-[#38bdf8] sm:text-xl">
                      {Number(
                        currentInnings.run_rate || 0
                      ).toFixed(2)}
                    </p>

                    <p className="mt-1 text-[8px] font-bold tracking-wider text-slate-400 sm:text-[9px]">
                      RUN RATE
                    </p>
                  </div>

                  <div className="min-w-0 rounded-xl border border-[#ef3038]/20 bg-[#0b1530]/70 p-2 sm:p-3">
                    <p className="score-number text-base font-black text-[#ff858a] sm:text-xl">
                      {currentInnings.total_extras ?? 0}
                    </p>

                    <p className="mt-1 text-[8px] font-bold tracking-wider text-slate-400 sm:text-[9px]">
                      EXTRAS
                    </p>
                  </div>
                </div>
              </div>

              <CaptainCard
                key={`${bowlingTeam.id}-bowling`}
                team={bowlingTeam}
                role="BOWLING"
              />
            </div>

            <div className="relative mx-auto mt-8 flex max-w-md items-center justify-center gap-3 border-t border-white/10 pt-5">
              <span className="text-xs font-black tracking-[.15em] text-white">
                {battingTeam.short_name}
              </span>

              <span className="rounded-lg border border-[#087bff]/30 bg-[#087bff]/10 px-3 py-1 text-[9px] font-black tracking-widest text-[#60a5fa]">
                VS
              </span>

              <span className="text-xs font-black tracking-[.15em] text-white">
                {bowlingTeam.short_name}
              </span>
            </div>
          </>
        ) : (
          <div className="relative mx-auto max-w-xl rounded-2xl border border-white/10 bg-[#0b1530]/60 p-8 text-center">
            <p className="text-sm font-bold text-white">
              No innings data available yet.
            </p>

            <p className="mt-2 text-xs text-slate-400">
              Team and captain information will appear when the innings starts.
            </p>
          </div>
        )}

        {error && (
          <p className="relative mt-4 text-center text-xs text-amber-400">
            Refresh failed. Showing the last available scoreboard.
          </p>
        )}
      </div>
    </section>
  );
}

export default LiveMatchCard;
