import axios, { AxiosError, AxiosInstance } from "axios";
import Cookies from "js-cookie";
import type {
  ChatMessage, ChatSession, Dataset, Experiment,
  MLModel, Project, PaginatedResponse, Token, User
} from "@/types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const api: AxiosInstance = axios.create({
  baseURL: `${API_BASE}/api/v1`,
  timeout: 30000,
  headers: { "Content-Type": "application/json" },
});

api.interceptors.request.use((config) => {
  const token = Cookies.get("access_token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (res) => res,
  async (error: AxiosError) => {
    if (error.response?.status === 401) {
      const refresh = Cookies.get("refresh_token");
      if (refresh) {
        try {
          const { data } = await axios.post<Token>(`${API_BASE}/api/v1/auth/refresh`, { refresh_token: refresh });
          Cookies.set("access_token", data.access_token, { secure: true, sameSite: "strict" });
          Cookies.set("refresh_token", data.refresh_token, { secure: true, sameSite: "strict" });
          if (error.config) {
            error.config.headers.Authorization = `Bearer ${data.access_token}`;
            return api.request(error.config);
          }
        } catch {
          Cookies.remove("access_token");
          Cookies.remove("refresh_token");
          if (typeof window !== "undefined") window.location.href = "/login";
        }
      }
    }
    return Promise.reject(error);
  }
);

// Auth
export const authApi = {
  register: (data: { email: string; username: string; password: string; full_name?: string }) =>
    api.post<User>("/auth/register", data).then((r) => r.data),
  login: (email: string, password: string) =>
    api.post<Token>("/auth/login", { email, password }).then((r) => r.data),
  refresh: (refresh_token: string) =>
    api.post<Token>("/auth/refresh", { refresh_token }).then((r) => r.data),
  me: () => api.get<User>("/auth/me").then((r) => r.data),
};

// Projects
export const projectsApi = {
  list: (page = 1, size = 20) =>
    api.get<PaginatedResponse<Project>>("/projects", { params: { page, size } }).then((r) => r.data),
  create: (data: { name: string; description?: string; tags?: string[] }) =>
    api.post<Project>("/projects", data).then((r) => r.data),
  get: (id: string) => api.get<Project>(`/projects/${id}`).then((r) => r.data),
  update: (id: string, data: Partial<Project>) =>
    api.patch<Project>(`/projects/${id}`, data).then((r) => r.data),
  delete: (id: string) => api.delete(`/projects/${id}`),
};

// Datasets
export const datasetsApi = {
  upload: (projectId: string, file: File, name?: string) => {
    const form = new FormData();
    form.append("file", file);
    if (name) form.append("name", name);
    return api.post<{ dataset_id: string; filename: string; status: string; message: string }>(
      `/projects/${projectId}/datasets`,
      form,
      { headers: { "Content-Type": "multipart/form-data" } }
    ).then((r) => r.data);
  },
  list: (projectId: string) =>
    api.get<Dataset[]>(`/projects/${projectId}/datasets`).then((r) => r.data),
  get: (projectId: string, datasetId: string) =>
    api.get<Dataset>(`/projects/${projectId}/datasets/${datasetId}`).then((r) => r.data),
};

// Experiments
export const experimentsApi = {
  create: (projectId: string, data: {
    name: string; dataset_id: string; target_column: string;
    description?: string; problem_type?: string; config?: Record<string, unknown>
  }) => api.post<Experiment>(`/projects/${projectId}/experiments`, data).then((r) => r.data),
  list: (projectId: string) =>
    api.get<Experiment[]>(`/projects/${projectId}/experiments`).then((r) => r.data),
  get: (projectId: string, experimentId: string) =>
    api.get<Experiment>(`/projects/${projectId}/experiments/${experimentId}`).then((r) => r.data),
};

// Models
export const modelsApi = {
  list: (projectId: string, experimentId?: string) =>
    api.get<MLModel[]>(`/projects/${projectId}/models`, { params: { experiment_id: experimentId } }).then((r) => r.data),
  compare: (projectId: string, experimentId: string) =>
    api.get(`/projects/${projectId}/models/${experimentId}/compare`).then((r) => r.data),
};

// Reports
export const reportsApi = {
  list: (projectId: string) =>
    api.get(`/projects/${projectId}/reports`).then((r) => r.data),
  download: (projectId: string, reportId: string) =>
    `${API_BASE}/api/v1/projects/${projectId}/reports/${reportId}/download`,
  view: (projectId: string, reportId: string) =>
    `${API_BASE}/api/v1/projects/${projectId}/reports/${reportId}/view`,
};

// Chat
export const chatApi = {
  createSession: (projectId: string) =>
    api.post<ChatSession>(`/projects/${projectId}/chat/sessions`).then((r) => r.data),
  listSessions: (projectId: string) =>
    api.get<ChatSession[]>(`/projects/${projectId}/chat/sessions`).then((r) => r.data),
  sendMessage: (projectId: string, sessionId: string, content: string) =>
    api.post<{ message: ChatMessage; session_id: string; sources?: unknown[] }>(
      `/projects/${projectId}/chat/sessions/${sessionId}/messages`,
      { content }
    ).then((r) => r.data),
};

export default api;
