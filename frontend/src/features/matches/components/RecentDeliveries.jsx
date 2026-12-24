import { CircleDot } from "lucide-react";

function RecentDeliveries({ deliveries = [] }) {
  const recentBalls = [...deliveries]
    .sort((a, b) => b.delivery_number - a.delivery_number)
    .slice(0, 12)
    .reverse();

  function getBallLabel(delivery) {
    if (delivery.wicket_type) {
      return "W";
    }

    if (delivery.extra_type) {
      return `${delivery.total_runs}${String(delivery.extra_type).slice(0, 2)}`;
    }

    return String(delivery.total_runs);
  }

  function getBallStyle(delivery) {
    if (delivery.wicket_type) {
      return "border-[#ef3038]/50 bg-[#ef3038]/15 text-[#ff646b] shadow-[0_0_14px_rgba(239,48,56,0.12)]";
    }

    if (delivery.total_runs === 6 && delivery.is_legal) {
      return "border-violet-400/40 bg-violet-500/15 text-violet-300";
    }

    if (delivery.total_runs === 4 && delivery.is_legal) {
      return "border-[#38bdf8]/40 bg-[#38bdf8]/15 text-[#38bdf8]";
    }

    if (delivery.total_runs === 0 && delivery.is_legal) {
      return "border-[#263858] bg-[#152442] text-slate-400";
    }

    return "border-[#087bff]/40 bg-[#087bff]/15 text-[#60a5fa]";
  }

  return (
    <section className="surface rounded-2xl p-5 sm:p-6">
      <div className="mb-5 flex items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <CircleDot size={16} className="text-[#38bdf8]" />

            <h3 className="text-sm font-extrabold text-primary">
              Ball-by-ball
            </h3>
          </div>

          <p className="mt-1 text-xs text-muted">
            The latest deliveries from this innings
          </p>
        </div>

        <span className="rounded-full border border-[#087bff]/20 bg-[#087bff]/10 px-2.5 py-1 text-[10px] font-bold text-[#60a5fa]">
          {recentBalls.length} BALLS
        </span>
      </div>

      {recentBalls.length === 0 ? (
        <div className="surface-soft rounded-xl p-5 text-center text-xs text-muted">
          No deliveries recorded yet.
        </div>
      ) : (
        <div className="flex flex-wrap gap-x-3 gap-y-4">
          {recentBalls.map((delivery) => (
            <div
              key={delivery.id}
              className="flex min-w-[42px] flex-col items-center gap-1.5"
            >
              <span
                className={`flex h-10 min-w-10 items-center justify-center rounded-xl border px-2 text-xs font-black transition hover:-translate-y-1 ${getBallStyle(
                  delivery
                )}`}
              >
                {getBallLabel(delivery)}
              </span>

              <span className="text-[9px] font-semibold tabular-nums text-subtle">
                {delivery.over_number}.{delivery.ball_in_over}
              </span>
            </div>
          ))}
        </div>
      )}

      <div className="mt-5 flex flex-wrap gap-x-4 gap-y-2 border-t border-app pt-4 text-[10px] font-semibold text-muted">
        <span className="flex items-center gap-1.5">
          <i className="h-2 w-2 rounded-full bg-[#38bdf8]" />
          FOUR
        </span>

        <span className="flex items-center gap-1.5">
          <i className="h-2 w-2 rounded-full bg-violet-400" />
          SIX
        </span>

        <span className="flex items-center gap-1.5">
          <i className="h-2 w-2 rounded-full bg-[#ef3038]" />
          WICKET
        </span>

        <span className="flex items-center gap-1.5">
          <i className="h-2 w-2 rounded-full bg-[#087bff]" />
          RUNS
        </span>
      </div>
    </section>
  );
}

export default RecentDeliveries;
