
import apiClient from "../../../services/apiClient";

const BASE_URL = "/ai-chat";

const aiAssistantService = {
  // Create a new AI conversation
  async createConversation(matchId = null, title = "New Match Conversation") {
    const response = await apiClient.post(`${BASE_URL}/conversations`, {
      match_id: matchId,
      title,
    });

    return response.data;
  },

  // Get all conversations belonging to current user
  async getConversations() {
    const response = await apiClient.get(`${BASE_URL}/conversations`);

    return response.data;
  },

  // Get conversation details and message history
  async getConversation(conversationId) {
    const response = await apiClient.get(
      `${BASE_URL}/conversations/${conversationId}`
    );

    return response.data;
  },

  // Send a message and receive the AI response
  async sendMessage(conversationId, content) {
    const response = await apiClient.post(
      `${BASE_URL}/conversations/${conversationId}/messages`,
      {
        content,
      }
    );

    return response.data;
  },
};

export default aiAssistantService;
