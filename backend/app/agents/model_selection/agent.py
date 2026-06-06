"""Model Selection Agent — picks optimal candidate models based on problem type and dataset characteristics."""

import numpy as np
import pandas as pd

from app.agents.state import AgentLog, PipelineState
from app.core.logging import get_logger

logger = get_logger(__name__)

_CLASSIFICATION_MODELS = [
    "logistic_regression",
    "random_forest",
    "xgboost",
    "lightgbm",
    "catboost",
]

_REGRESSION_MODELS = [
    "linear_regression",
    "random_forest_regressor",
    "xgboost_regressor",
    "lightgbm_regressor",
    "catboost_regressor",
]

_TIME_SERIES_MODELS = [
    "prophet",
    "arima",
    "lstm_forecast",
]

_CLUSTERING_MODELS = [
    "kmeans",
    "dbscan",
    "hierarchical",
]


def _select_based_on_data_size(models: list[str], n_rows: int, n_features: int) -> list[str]:
    """Filter or prioritize models based on dataset size."""
    selected = list(models)

    # For very small datasets, prefer simpler models
    if n_rows < 500:
        heavy = {"xgboost", "lightgbm", "catboost", "xgboost_regressor", "lightgbm_regressor", "catboost_regressor"}
        selected = [m for m in selected if m not in heavy] or models[:3]

    # For large datasets (>100k), prefer tree-based (skip logistic/linear)
    if n_rows > 100_000:
        light = {"logistic_regression", "linear_regression"}
        selected = [m for m in selected if m not in light] or models

    return selected[:5]  # cap at 5 candidates


def run_model_selection(state: PipelineState) -> PipelineState:
    logger.info("model_selection_start", experiment_id=state["experiment_id"])
    logs: list[AgentLog] = list(state.get("agent_logs", []))

    try:
        problem_type = state.get("problem_type", "classification")

        # Load dataset to get shape
        dataset_path = state.get("engineered_dataset_path") or state.get("cleaned_dataset_path") or state["dataset_path"]
        df = pd.read_csv(dataset_path, nrows=1)
        n_features = df.shape[1] - (1 if state.get("target_column") else 0)

        full_df_shape = sum(1 for _ in open(dataset_path)) - 1  # row count

        if problem_type == "classification":
            candidate_pool = _CLASSIFICATION_MODELS
        elif problem_type == "regression":
            candidate_pool = _REGRESSION_MODELS
        elif problem_type == "time_series":
            candidate_pool = _TIME_SERIES_MODELS
        elif problem_type == "clustering":
            candidate_pool = _CLUSTERING_MODELS
        else:
            candidate_pool = _CLASSIFICATION_MODELS

        selected = _select_based_on_data_size(candidate_pool, full_df_shape, n_features)

        logs.append(AgentLog(
            agent="model_selection",
            status="success",
            message=f"Selected {len(selected)} candidate models for {problem_type}: {selected}",
            data={"selected_models": selected, "problem_type": problem_type},
        ))

        logger.info("model_selection_done", selected=selected)
        return {
            **state,
            "selected_models": selected,
            "agent_logs": logs,
            "error": None,
        }

    except Exception as exc:
        logger.error("model_selection_failed", error=str(exc))
        logs.append(AgentLog(agent="model_selection", status="failed", message=str(exc), data=None))
        return {**state, "agent_logs": logs, "error": str(exc), "failed_agent": "model_selection"}
