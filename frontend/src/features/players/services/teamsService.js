
import apiClient from "../../../services/apiClient";

const BASE_URL = "/teams";

const teamsService = {
  async getAllTeams() {
    const response = await apiClient.get(`${BASE_URL}/`);
    return response.data;
  },

  async createTeam(teamData) {
    const response = await apiClient.post(`${BASE_URL}/`, teamData);
    return response.data;
  },
};

export default teamsService;
