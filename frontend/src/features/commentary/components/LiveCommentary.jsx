import { useEffect, useRef } from "react";
import {
  Sparkles,
  MessageSquareText,
  WandSparkles,
} from "lucide-react";

function LiveCommentary({ commentary = [] }) {
  const containerRef = useRef(null);

  useEffect(() => {
    if (containerRef.current) {
      containerRef.current.scrollTop =
        containerRef.current.scrollHeight;
    }
  }, [commentary.length]);

  return (
    <section className="flex min-h-[360px] flex-col overflow-hidden rounded-2xl border border-[#087bff]/25 bg-gradient-to-b from-[#14264a] to-[#0d1730] shadow-lg shadow-blue-950/20">
      <div className="flex items-center justify-between border-b border-[#087bff]/20 bg-[#087bff]/[0.07] px-5 py-4">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-[#087bff]/30 bg-[#087bff]/15 text-[#38bdf8]">
            <Sparkles size={19} />
          </div>

          <div>
            <h3 className="text-sm font-extrabold text-white">
              AI commentary
            </h3>

            <p className="mt-0.5 text-[10px] text-slate-400">
              Generated live by Groq
            </p>
          </div>
        </div>

        <span className="rounded-full border border-[#087bff]/30 bg-[#087bff]/15 px-2.5 py-1 text-[10px] font-bold text-[#60a5fa]">
          {commentary.length} UPDATES
        </span>
      </div>

      <div
        ref={containerRef}
        className="kb-scrollbar max-h-[580px] flex-1 space-y-3 overflow-y-auto p-4"
      >
        {commentary.length === 0 ? (
          <div className="flex min-h-[270px] flex-col items-center justify-center px-4 text-center">
            <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl border border-[#087bff]/30 bg-[#087bff]/10 text-[#38bdf8]">
              <WandSparkles size={22} />
            </div>

            <p className="text-sm font-bold text-white">
              Waiting for the next moment
            </p>

            <p className="mt-1 max-w-[220px] text-xs leading-5 text-slate-400">
              AI-generated ball-by-ball insights will appear here as the match unfolds.
            </p>
          </div>
        ) : (
          commentary.map((item, index) => (
            <article
              key={item.id || item.delivery_id || index}
              className="rounded-xl border border-[#263858] bg-[#0b1530]/80 p-3.5 transition hover:border-[#087bff]/40"
            >
              <div className="mb-2 flex items-center justify-between gap-2">
                <span className="flex items-center gap-1.5 text-[9px] font-black tracking-[.15em] text-[#38bdf8]">
                  <Sparkles size={11} />
                  KRIKBUZZ AI
                </span>

                <time className="text-[9px] font-medium text-slate-500">
                  {item.created_at
                    ? new Date(item.created_at).toLocaleTimeString([], {
                        hour: "2-digit",
                        minute: "2-digit",
                      })
                    : "LIVE"}
                </time>
              </div>

              <p className="text-xs leading-[1.8] text-slate-200">
                {item.commentary_text ||
                  item.text ||
                  "Commentary unavailable"}
              </p>
            </article>
          ))
        )}
      </div>

      <div className="flex items-center gap-2 border-t border-[#087bff]/20 bg-[#087bff]/[0.05] px-5 py-3 text-[10px] text-slate-400">
        <MessageSquareText size={14} className="text-[#38bdf8]" />
        Commentary updates automatically with every delivery.
      </div>
    </section>
  );
}

export default LiveCommentary;
