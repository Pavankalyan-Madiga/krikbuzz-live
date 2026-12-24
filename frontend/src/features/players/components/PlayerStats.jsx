
import { Users, Shield, Award } from "lucide-react";

function StatCard({ title, value, icon: Icon, description }) {
  return (
    <div className="surface rounded-2xl border border-app p-5">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm text-muted">{title}</p>
          <h3 className="mt-2 text-2xl font-bold text-app">
            {value}
          </h3>
          <p className="mt-1 text-xs text-muted">{description}</p>
        </div>

        <div className="rounded-xl bg-emerald-500/10 p-3">
          <Icon className="h-5 w-5 text-emerald-500" />
        </div>
      </div>
    </div>
  );
}

function PlayerStats({ players = [], teams = [] }) {
  const roleCount = new Set(
    players
      .map((player) => player.role?.trim().toLowerCase())
      .filter(Boolean)
  ).size;

  const stats = [
    {
      title: "Total Players",
      value: players.length,
      icon: Users,
      description: "Registered players",
    },
    {
      title: "Teams",
      value: teams.length,
      icon: Shield,
      description: "Available teams",
    },
    {
      title: "Playing Roles",
      value: roleCount,
      icon: Award,
      description: "Different player roles",
    },
  ];

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
      {stats.map((stat) => (
        <StatCard key={stat.title} {...stat} />
      ))}
    </div>
  );
}

export default PlayerStats;
