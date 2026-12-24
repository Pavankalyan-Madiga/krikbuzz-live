import apiClient from "../../../services/apiClient";

const leaderboardService = {
  async getMatchLeaderboard(matchId) {
    const response = await apiClient.get(
      `/predictions/leaderboard/${matchId}`
    );

    return response.data;
  },

  async getMatches() {
    const response = await apiClient.get("/matches/");
    return response.data;
  }
};

export default leaderboardService;
