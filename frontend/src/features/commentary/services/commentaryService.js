import apiClient from "../../../services/apiClient";

const commentaryService = {
  async getMatchCommentary(matchId) {
    const response = await apiClient.get(
      `/ai-commentary/matches/${matchId}`,
      {
        params: {
          limit: 100
        }
      }
    );

    return response.data;
  }
};

export default commentaryService;
