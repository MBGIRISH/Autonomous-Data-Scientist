export interface User {
  id: string;
  email: string;
  username: string;
  full_name: string | null;
  role: "admin" | "data_scientist" | "viewer";
  is_active: boolean;
  created_at: string;
}

export interface Token {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface Project {
  id: string;
  name: string;
  description: string | null;
  status: "created" | "processing" | "completed" | "failed";
  owner_id: string;
  problem_type: string | null;
  target_column: string | null;
  tags: string[] | null;
  created_at: string;
  updated_at: string;
}

export interface Dataset {
  id: string;
  project_id: string;
  name: string;
  original_filename: string;
  file_size_bytes: number | null;
  file_format: string | null;
  status: string;
  num_rows: number | null;
  num_columns: number | null;
  column_types: Record<string, string> | null;
  missing_stats: Record<string, number> | null;
  profile_summary: Record<string, unknown> | null;
  eda_charts: Record<string, unknown> | null;
  cleaning_log: string[] | null;
  created_at: string;
  updated_at: string;
}

export interface Experiment {
  id: string;
  project_id: string;
  name: string;
  description: string | null;
  status: ExperimentStatus;
  problem_type: string | null;
  target_column: string | null;
  config: Record<string, unknown> | null;
  agent_logs: AgentLog[];
  best_model_id: string | null;
  created_at: string;
  updated_at: string;
}

export type ExperimentStatus =
  | "pending"
  | "planning"
  | "cleaning"
  | "eda"
  | "feature_engineering"
  | "model_selection"
  | "training"
  | "hyperparameter_tuning"
  | "evaluation"
  | "explainability"
  | "report_generation"
  | "completed"
  | "failed";

export interface AgentLog {
  agent: string;
  status: "success" | "failed" | "running";
  message: string;
  data: Record<string, unknown> | null;
  timestamp?: string;
}

export interface MLModel {
  id: string;
  experiment_id: string;
  name: string;
  algorithm: string;
  framework: string | null;
  status: string;
  version: number;
  hyperparameters: Record<string, unknown> | null;
  best_hyperparameters: Record<string, unknown> | null;
  train_metrics: Record<string, number> | null;
  val_metrics: Record<string, number> | null;
  test_metrics: Record<string, number> | null;
  cv_scores: Record<string, number[]> | null;
  feature_importance: Record<string, number> | null;
  training_time_seconds: number | null;
  created_at: string;
  updated_at: string;
}

export interface ChatMessage {
  id: string;
  session_id: string;
  role: "user" | "assistant" | "system";
  content: string;
  context_used: Array<{ source: string; score: number }> | null;
  created_at: string;
}

export interface ChatSession {
  id: string;
  project_id: string;
  user_id: string;
  title: string | null;
  messages: ChatMessage[];
  created_at: string;
}

export interface ApiError {
  detail: string;
  status_code?: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
}
