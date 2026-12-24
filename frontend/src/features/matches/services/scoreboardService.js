import apiClient from "../../../services/apiClient";

const scoreboardService = {
  async getScoreboard(matchId) {
    const response = await apiClient.get(`/scoreboard/${matchId}`);
    return response.data;
  }
};

export default scoreboardService;
