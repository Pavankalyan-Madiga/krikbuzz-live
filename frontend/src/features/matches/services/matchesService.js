import apiClient from "../../../services/apiClient";

const matchesService = {
  async getAllMatches() {
    const response = await apiClient.get("/matches/");
    return response.data;
  },

  async getMatchById(matchId) {
    const response = await apiClient.get(`/matches/${matchId}`);
    return response.data;
  }
};

export default matchesService;
