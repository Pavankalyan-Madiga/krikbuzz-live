import { createBrowserRouter } from "react-router-dom";

import ProtectedRoute from "../features/auth/components/ProtectedRoute";
import LoginPage from "../features/auth/pages/LoginPage";
import RegisterPage from "../features/auth/pages/RegisterPage";

import DashboardLayout from "../features/dashboard/components/DashboardLayout";
import DashboardPage from "../features/dashboard/pages/DashboardPage";

import LiveMatchesPage from "../features/matches/pages/LiveMatchesPage";
import PredictionsPage from "../features/predictions/pages/PredictionsPage";
import LeaderboardPage from "../features/leaderboard/pages/LeaderboardPage";
import FanChatPage from "../features/chat/pages/FanChatPage";
import MatchAIPage from "../features/ai-assistant/pages/MatchAIPage";
import PlayersPage from "../features/players/pages/PlayersPage";

function ComingSoon({ title }) {
  return (
    <div className="rounded-xl border border-slate-800 bg-[#111827] p-8 text-white">
      <h1 className="text-2xl font-bold">{title}</h1>
      <p className="mt-2 text-slate-400">This module is coming soon.</p>
    </div>
  );
}

export const router = createBrowserRouter([
  {
    path: "/login",
    element: <LoginPage />,
  },
  {
    path: "/register",
    element: <RegisterPage />,
  },
  {
    element: <ProtectedRoute />,
    children: [
      {
        element: <DashboardLayout />,
        children: [
          {
            path: "/",
            element: <DashboardPage />,
          },
          {
            path: "/matches",
            element: <LiveMatchesPage />,
          },
          {
            path: "/matches/:matchId",
            element: <ComingSoon title="Match Centre" />,
          },
          {
            path: "/predictions",
            element: <PredictionsPage />,
          },
          {
            path: "/leaderboard",
            element: <LeaderboardPage />,
          },
          {
            path: "/chat",
            element: <FanChatPage />,
          },
          {
            path: "/ai-assistant",
            element: <MatchAIPage />,
          },
          {
            path: "/match-ai",
            element: <MatchAIPage />,
          },
          {
            path: "players",
            element: <PlayersPage />,
          },
        ],
      },
    ],
  },
]);
