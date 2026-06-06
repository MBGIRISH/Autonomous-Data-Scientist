"""Tests for Planner Agent."""

import os
import tempfile
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from app.agents.planner.agent import _build_dataset_description, run_planner
from app.agents.state import PipelineState


def _make_state(csv_path: str, target: str | None = None) -> PipelineState:
    return {
        "experiment_id": "test-exp-001",
        "project_id": "test-proj-001",
        "dataset_path": csv_path,
        "target_column": target,
        "problem_type": None,
        "recommended_pipeline": None,
        "feature_columns": None,
        "datetime_columns": [],
        "text_columns": [],
        "categorical_columns": [],
        "numerical_columns": [],
        "cleaned_dataset_path": None,
        "cleaning_report": None,
        "eda_summary": None,
        "chart_paths": [],
        "correlation_matrix": None,
        "engineered_dataset_path": None,
        "feature_names": None,
        "preprocessing_pipeline_path": None,
        "selected_models": None,
        "trained_models": None,
        "tuned_models": None,
        "evaluation_results": None,
        "best_model_id": None,
        "best_model_metrics": None,
        "shap_summary_path": None,
        "feature_importance": None,
        "lime_examples": None,
        "report_paths": None,
        "agent_logs": [],
        "error": None,
        "failed_agent": None,
    }


def test_build_dataset_description():
    df = pd.DataFrame({
        "age": [25, 30, 35],
        "income": [50000, 60000, 70000],
        "label": ["yes", "no", "yes"],
    })
    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
        df.to_csv(f.name, index=False)
        desc = _build_dataset_description(pd.read_csv(f.name), "label")
    os.unlink(f.name)
    assert "shape" in desc
    assert "label" in desc


@patch("app.agents.planner.agent.ChatGoogleGenerativeAI")
def test_run_planner_classification(mock_llm_class):
    mock_llm = MagicMock()
    mock_response = MagicMock()
    mock_response.content = '{"problem_type": "classification", "target_column": "label", "reasoning": "binary target", "recommended_pipeline": ["clean", "eda"], "datetime_columns": [], "text_columns": [], "categorical_columns": ["label"], "numerical_columns": ["age", "income"]}'
    mock_llm.invoke.return_value = mock_response
    mock_llm_class.return_value = mock_llm

    df = pd.DataFrame({"age": [25, 30], "income": [50000, 60000], "label": ["yes", "no"]})
    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
        df.to_csv(f.name, index=False)
        csv_path = f.name

    state = _make_state(csv_path, "label")
    result = run_planner(state)
    os.unlink(csv_path)

    assert result["problem_type"] == "classification"
    assert result["target_column"] == "label"
    assert result["error"] is None
    assert len(result["agent_logs"]) > 0
    assert result["agent_logs"][-1]["agent"] == "planner"
    assert result["agent_logs"][-1]["status"] == "success"


@patch("app.agents.planner.agent.ChatGoogleGenerativeAI")
def test_run_planner_handles_llm_failure(mock_llm_class):
    mock_llm = MagicMock()
    mock_llm.invoke.side_effect = Exception("API error")
    mock_llm_class.return_value = mock_llm

    df = pd.DataFrame({"x": [1, 2], "y": [3, 4]})
    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
        df.to_csv(f.name, index=False)
        csv_path = f.name

    state = _make_state(csv_path)
    result = run_planner(state)
    os.unlink(csv_path)

    assert result["error"] is not None
    assert result["failed_agent"] == "planner"
