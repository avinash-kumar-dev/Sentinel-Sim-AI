import axios from "axios";

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://localhost:8000",
  headers: { "Content-Type": "application/json" },
});

// Graph endpoints
export const buildGraph = (data: FormData) => api.post("/graph/build", data);
export const getGraphStats = () => api.get("/graph/stats");
export const listTemplates = () => api.get("/graph/templates");
export const semanticSearch = (query: string, n: number = 5) =>
  api.get(`/graph/search?query=${encodeURIComponent(query)}&n=${n}`);

// Health
export const healthCheck = () => api.get("/health");
