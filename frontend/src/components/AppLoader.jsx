import { Activity } from "lucide-react";

function AppLoader({
  message = "Preparing your cricket experience...",
  fullScreen = true,
}) {
  return (
    <div
      className={`flex items-center justify-center ${
        fullScreen
          ? "fixed inset-0 z-[9999] min-h-screen bg-[#080d20]"
          : "min-h-[500px] w-full bg-transparent"
      } overflow-hidden text-white`}
    >
      <div className="relative flex flex-col items-center">
        <div className="absolute h-40 w-40 rounded-full bg-blue-500/[0.12] blur-[70px]" />

        <div className="relative mb-6 flex h-24 w-24 items-center justify-center">
          <div className="absolute inset-0 animate-spin rounded-full border-[3px] border-transparent border-t-[#087bff] border-r-[#ef3038]" />

          <div className="absolute inset-3 rounded-full border border-blue-400/20 bg-blue-500/[0.08]" />

          <div className="relative flex h-12 w-12 items-center justify-center rounded-full bg-[#111c38]">
            <Activity
              size={27}
              strokeWidth={2}
              className="text-[#087bff]"
            />
          </div>

          <span className="absolute -right-1 top-2 h-2.5 w-2.5 animate-pulse rounded-full bg-[#ef3038] shadow-[0_0_14px_#ef3038]" />
        </div>

        <h2 className="text-lg font-black tracking-[0.12em]">
          KRIKBUZZ
        </h2>

        <p className="mt-2 text-xs font-medium tracking-wide text-slate-400">
          THE CRICKET CENTRE
        </p>

        <p className="mt-4 text-xs text-slate-400">
          {message}
        </p>

        <div className="mt-6 h-1 w-40 overflow-hidden rounded-full bg-[#1c3155]">
          <div className="h-full w-1/2 animate-[loader_1.4s_ease-in-out_infinite] rounded-full bg-gradient-to-r from-[#087bff] to-[#ef3038]" />
        </div>
      </div>
    </div>
  );
}

export default AppLoader;
