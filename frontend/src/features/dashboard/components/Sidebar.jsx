import { NavLink } from "react-router-dom";
import {
  LayoutDashboard,
  Radio,
  Trophy,
  Target,
  MessageCircle,
  Bot,
  Users,
  X,
  ChevronRight,
} from "lucide-react";

const sections = [
  {
    title: "MATCH CENTRE",
    items: [
      { name: "Overview", path: "/", icon: LayoutDashboard },
      { name: "Live matches", path: "/matches", icon: Radio },
      { name: "Predictions", path: "/predictions", icon: Target },
      { name: "Leaderboard", path: "/leaderboard", icon: Trophy },
    ],
  },
  {
    title: "COMMUNITY",
    items: [
      { name: "Fan chat", path: "/chat", icon: MessageCircle },
      { name: "Match AI", path: "/ai-assistant", icon: Bot },
      { name: "Players", path: "/players", icon: Users },
    ],
  },
];

function Sidebar({ isOpen, onClose }) {
  return (
    <>
      {isOpen && (
        <button
          aria-label="Close navigation overlay"
          onClick={onClose}
          className="fixed inset-0 z-40 bg-black/70 backdrop-blur-sm lg:hidden"
        />
      )}

      <aside
        className={`app-sidebar fixed inset-y-0 left-0 z-50 flex w-[264px] flex-col border-r border-[#263858] transition-transform duration-300 ${
          isOpen ? "translate-x-0" : "-translate-x-full"
        } lg:translate-x-0`}
      >
        <div className="flex h-[76px] items-center justify-between border-b border-[#263858] bg-[#0b1530] px-5">
          <NavLink
            to="/"
            onClick={onClose}
            className="flex items-center gap-3"
          >
            <img
              src="/K%20Orbital%20Cricket%20Logo.png"
              alt="Krikbuzz logo"
              className="h-11 w-11 rounded-xl object-contain shadow-lg shadow-blue-500/20"
            />

            <div>
              <div className="text-[17px] font-black tracking-tight text-white">
                KRIKBUZZ
              </div>
              <div className="mt-0.5 text-[9px] font-bold tracking-[.24em] text-[#38bdf8]">
                THE CRICKET CENTRE
              </div>
            </div>
          </NavLink>

          <button
            onClick={onClose}
            className="text-slate-400 hover:text-white lg:hidden"
            aria-label="Close sidebar"
          >
            <X size={20} />
          </button>
        </div>

        <nav className="kb-scrollbar flex-1 space-y-8 overflow-y-auto px-4 py-7">
          {sections.map((section) => (
            <div key={section.title}>
              <p className="mb-3 px-3 text-[10px] font-extrabold tracking-[.2em] text-slate-500">
                {section.title}
              </p>

              <div className="space-y-1.5">
                {section.items.map((item) => {
                  const Icon = item.icon;

                  return (
                    <NavLink
                      key={item.path}
                      to={item.path}
                      end={item.path === "/"}
                      onClick={onClose}
                      className={({ isActive }) =>
                        `group flex items-center gap-3 rounded-xl border px-3.5 py-3 text-[13px] font-semibold transition-all duration-200 ${
                          isActive
                            ? "border-[#087bff]/30 bg-gradient-to-r from-[#087bff]/25 to-[#087bff]/5 text-[#60a5fa] shadow-[inset_3px_0_0_#087bff]"
                            : "border-transparent text-slate-400 hover:border-[#263858] hover:bg-[#152442] hover:text-white"
                        }`
                      }
                    >
                      {({ isActive }) => (
                        <>
                          <Icon
                            size={18}
                            strokeWidth={2}
                            className={
                              isActive
                                ? "text-[#38bdf8]"
                                : "text-slate-500 group-hover:text-[#38bdf8]"
                            }
                          />

                          <span className="flex-1">{item.name}</span>

                          {item.path === "/matches" && (
                            <span className="h-2 w-2 animate-pulse rounded-full bg-[#ef3038] shadow-[0_0_10px_#ef3038]" />
                          )}

                          {item.path === "/" && (
                            <ChevronRight
                              size={15}
                              className={isActive ? "text-[#38bdf8]" : "opacity-40"}
                            />
                          )}
                        </>
                      )}
                    </NavLink>
                  );
                })}
              </div>
            </div>
          ))}
        </nav>

        <div className="border-t border-[#263858] bg-[#0b1530] p-4">
          <div className="rounded-2xl border border-[#087bff]/20 bg-gradient-to-br from-[#087bff]/20 via-[#111c38] to-[#152442] p-4">
            <div className="mb-2 flex items-center gap-2">
              <span className="h-2 w-2 animate-pulse rounded-full bg-[#ef3038] shadow-[0_0_10px_#ef3038]" />
              <span className="text-[10px] font-extrabold tracking-[.16em] text-[#38bdf8]">
                MATCH DAY MODE
              </span>
            </div>

            <p className="text-sm font-bold text-white">
              Every ball matters.
            </p>

            <p className="mt-1 text-xs leading-5 text-slate-400">
              Follow the action, make your call and stay in the game.
            </p>
          </div>

          <p className="mt-4 px-2 text-[10px] text-slate-500">
            Krikbuzz · Match centre
          </p>
        </div>
      </aside>
    </>
  );
}

export default Sidebar;
