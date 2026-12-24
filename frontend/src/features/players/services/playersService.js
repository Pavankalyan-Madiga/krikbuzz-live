
import apiClient from "../../../services/apiClient";

const BASE_URL = "/players";

const playersService = {
  async getAllPlayers() {
    const response = await apiClient.get(`${BASE_URL}/`);
    return response.data;
  },

  async getPlayersByTeam(teamId) {
    const response = await apiClient.get(`${BASE_URL}/team/${teamId}`);
    return response.data;
  },

  async createPlayer(playerData) {
    const response = await apiClient.post(`${BASE_URL}/`, playerData);
    return response.data;
  },
};

export default playersService;
