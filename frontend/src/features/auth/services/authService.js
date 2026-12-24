import apiClient from "../../../services/apiClient";

const authService = {
  async register(userData) {
    const response = await apiClient.post("/auth/register", userData);
    return response.data;
  },

  async login(credentials) {
    const response = await apiClient.post("/auth/login", credentials);
    return response.data;
  },

  async getProfile() {
    const response = await apiClient.get("/auth/me");
    return response.data;
  }
};

export default authService;
