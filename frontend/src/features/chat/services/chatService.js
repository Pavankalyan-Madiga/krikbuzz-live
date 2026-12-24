import apiClient from "../../../services/apiClient";

const chatService = {
  async getMessages(matchId) {
    const response = await apiClient.get(
      `/chat/${matchId}/messages`,
      {
        params: {
          limit: 50
        }
      }
    );

    return response.data;
  },

  async sendMessage(matchId, message) {
    const response = await apiClient.post(
      `/chat/${matchId}/messages`,
      {
        message
      }
    );

    return response.data;
  }
};

export default chatService;
