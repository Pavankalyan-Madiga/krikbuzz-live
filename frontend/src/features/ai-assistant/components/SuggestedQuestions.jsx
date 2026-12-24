import { TrendingUp, Target, Trophy, Activity, CircleHelp } from "lucide-react";

const questions = [
  {
    icon: TrendingUp,
    title: "Analyse the match",
    question: "Analyse the current match situation.",
  },
  {
    icon: Target,
    title: "Winning chances",
    question: "What factors will influence the result of this match?",
  },
  {
    icon: Trophy,
    title: "Player performance",
    question: "Analyse the important player performances in this match.",
  },
  {
    icon: Activity,
    title: "Run rate analysis",
    question: "Explain the current run rate and scoring requirements.",
  },
  {
    icon: CircleHelp,
    title: "Explain cricket",
    question: "Explain an important cricket rule with an example.",
  },
];

export default function SuggestedQuestions({ onSelect, disabled }) {
  return (
    <div className="space-y-3">
      <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
        Suggested questions
      </p>

      <div className="flex flex-wrap gap-2">
        {questions.map((item) => {
          const Icon = item.icon;

          return (
            <button
              key={item.title}
              disabled={disabled}
              onClick={() => onSelect(item.question)}
              className="flex items-center gap-2 rounded-xl border border-slate-200 px-3 py-2 text-xs text-slate-600 transition hover:border-emerald-500 hover:bg-emerald-500/5 hover:text-emerald-600 disabled:opacity-40 dark:border-slate-700 dark:text-slate-300"
            >
              <Icon size={14} />
              {item.title}
            </button>
          );
        })}
      </div>
    </div>
  );
}
