import apiClient from "../../../services/apiClient";

const predictionService = {
  async getMatches() {
    const response = await apiClient.get("/matches/");
    return response.data;
  },

  async getInnings() {
    const response = await apiClient.get("/innings/");
    return response.data;
  },

  async submitPrediction(predictionData) {
    const response = await apiClient.post(
      "/predictions",
      predictionData
    );

    return response.data;
  },

  async getMatchPredictions(matchId) {
    const response = await apiClient.get(
      `/predictions/match/${matchId}`
    );

    return response.data;
  },

  async getMyPredictions(matchId) {
    const response = await apiClient.get(
      `/predictions/my/${matchId}`
    );

    return response.data;
  }
};

export default predictionService;
