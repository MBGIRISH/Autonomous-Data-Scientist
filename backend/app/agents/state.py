"""Shared state definition for the LangGraph autonomous data scientist pipeline."""

from typing import Annotated, Any, TypedDict

from langgraph.graph.message import add_messages


class AgentLog(TypedDict):
    agent: str
    status: str
    message: str
    data: dict[str, Any] | None


class PipelineState(TypedDict):
    """Complete shared state flowing through all pipeline agents."""

    # Identity
    experiment_id: str
    project_id: str
    dataset_path: str
    target_column: str | None

    # Planner output
    problem_type: str | None          # classification | regression | time_series | clustering
    recommended_pipeline: list[str] | None
    feature_columns: list[str] | None
    datetime_columns: list[str] | None
    text_columns: list[str] | None
    categorical_columns: list[str] | None
    numerical_columns: list[str] | None

    # Data Cleaning output
    cleaned_dataset_path: str | None
    cleaning_report: dict[str, Any] | None

    # EDA output
    eda_summary: dict[str, Any] | None
    chart_paths: list[str] | None
    correlation_matrix: list[list[float]] | None

    # Feature Engineering output
    engineered_dataset_path: str | None
    feature_names: list[str] | None
    preprocessing_pipeline_path: str | None

    # Model Selection output
    selected_models: list[str] | None

    # Training output
    trained_models: list[dict[str, Any]] | None   # [{model_id, name, metrics, path}]

    # Hyperparameter Tuning output
    tuned_models: list[dict[str, Any]] | None

    # Evaluation output
    evaluation_results: dict[str, Any] | None
    best_model_id: str | None
    best_model_metrics: dict[str, Any] | None

    # Explainability output
    shap_summary_path: str | None
    feature_importance: dict[str, float] | None
    lime_examples: list[dict] | None

    # Report
    report_paths: dict[str, str] | None    # {"pdf": "...", "html": "...", "markdown": "..."}

    # Agent audit log (append-only via add_messages pattern)
    agent_logs: list[AgentLog]

    # Error state
    error: str | None
    failed_agent: str | None
