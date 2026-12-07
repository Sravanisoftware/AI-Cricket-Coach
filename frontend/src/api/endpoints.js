import apiClient from "./client";

export const authApi = {
  register: (payload) => apiClient.post("/auth/register", payload).then((r) => r.data),
  login: (payload) => apiClient.post("/auth/login", payload).then((r) => r.data),
  me: () => apiClient.get("/auth/me").then((r) => r.data),
  updateMe: (payload) => apiClient.patch("/auth/me", payload).then((r) => r.data),
};

export const profileApi = {
  get: () => apiClient.get("/profile").then((r) => r.data),
  upsert: (payload) => apiClient.put("/profile", payload).then((r) => r.data),
};

export const performanceApi = {
  list: (limit = 30) => apiClient.get(`/performance?limit=${limit}`).then((r) => r.data),
  summary: (limit = 15) => apiClient.get(`/performance/summary?limit=${limit}`).then((r) => r.data),
  create: (payload) => apiClient.post("/performance", payload).then((r) => r.data),
  remove: (id) => apiClient.delete(`/performance/${id}`).then((r) => r.data),
};

export const trainingApi = {
  list: () => apiClient.get("/training-plans").then((r) => r.data),
  generate: (payload) => apiClient.post("/training-plans/generate", payload).then((r) => r.data),
  updateStatus: (planId, status) =>
    apiClient.patch(`/training-plans/${planId}/status`, { status }).then((r) => r.data),
  updateDrill: (drillId, payload) =>
    apiClient.patch(`/training-plans/drills/${drillId}`, payload).then((r) => r.data),
};

export const chatApi = {
  listSessions: () => apiClient.get("/chat/sessions").then((r) => r.data),
  createSession: (payload) => apiClient.post("/chat/sessions", payload).then((r) => r.data),
  getSession: (id) => apiClient.get(`/chat/sessions/${id}`).then((r) => r.data),
  deleteSession: (id) => apiClient.delete(`/chat/sessions/${id}`).then((r) => r.data),
};

export const quizApi = {
  list: () => apiClient.get("/quizzes").then((r) => r.data),
  attempts: () => apiClient.get("/quizzes/attempts").then((r) => r.data),
  generate: (payload) => apiClient.post("/quizzes/generate", payload).then((r) => r.data),
  get: (id) => apiClient.get(`/quizzes/${id}`).then((r) => r.data),
  submit: (id, answers) => apiClient.post(`/quizzes/${id}/submit`, { answers }).then((r) => r.data),
};

export const knowledgeApi = {
  list: () => apiClient.get("/knowledge").then((r) => r.data),
  seed: () => apiClient.post("/knowledge/seed").then((r) => r.data),
  upload: (formData) =>
    apiClient
      .post("/knowledge/upload", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      })
      .then((r) => r.data),
  remove: (id) => apiClient.delete(`/knowledge/${id}`).then((r) => r.data),
};
