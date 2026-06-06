"""Tests for Data Cleaning Agent."""

import os
import tempfile

import numpy as np
import pandas as pd
import pytest

from app.agents.data_cleaning.agent import (
    _handle_missing_values,
    _remove_duplicates,
    _treat_outliers,
    run_data_cleaning,
)


def test_remove_duplicates():
    df = pd.DataFrame({"a": [1, 1, 2], "b": [3, 3, 4]})
    cleaned, logs = _remove_duplicates(df)
    assert len(cleaned) == 2
    assert any("1 duplicate" in log for log in logs)


def test_remove_duplicates_none():
    df = pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]})
    cleaned, logs = _remove_duplicates(df)
    assert len(cleaned) == 3
    assert any("No duplicate" in log for log in logs)


def test_handle_missing_values_median_imputation():
    df = pd.DataFrame({"x": [1.0, None, 3.0, 4.0, 5.0], "cat": ["a", None, "b", "a", "b"]})
    cleaned, logs = _handle_missing_values(df, ["x"], ["cat"])
    assert not cleaned["x"].isnull().any()
    assert not cleaned["cat"].isnull().any()


def test_handle_missing_values_drops_high_missing():
    df = pd.DataFrame({"x": [None] * 8 + [1.0, 2.0], "y": list(range(10))})
    cleaned, logs = _handle_missing_values(df, ["x", "y"], [])
    assert "x" not in cleaned.columns


def test_treat_outliers():
    values = [10.0] * 95 + [1000.0, -1000.0, 999.0, -999.0, 500.0]
    df = pd.DataFrame({"x": values})
    cleaned, logs = _treat_outliers(df, ["x"])
    assert cleaned["x"].max() < 1000.0


def _make_minimal_state(csv_path: str) -> dict:
    return {
        "experiment_id": "test-clean-001",
        "project_id": "test-proj-001",
        "dataset_path": csv_path,
        "target_column": "label",
        "problem_type": "classification",
        "numerical_columns": ["age", "income"],
        "categorical_columns": ["category"],
        "datetime_columns": [],
        "text_columns": [],
        "cleaned_dataset_path": None,
        "cleaning_report": None,
        "eda_summary": None,
        "chart_paths": [],
        "correlation_matrix": None,
        "engineered_dataset_path": None,
        "feature_names": None,
        "preprocessing_pipeline_path": None,
        "recommended_pipeline": None,
        "feature_columns": None,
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


def test_run_data_cleaning_full(tmp_path):
    df = pd.DataFrame({
        "age": [25, 30, None, 25, 30],
        "income": [50000, 60000, 70000, 50000, 60000],
        "category": ["A", "B", None, "A", "B"],
        "label": [0, 1, 0, 0, 1],
    })
    csv_path = str(tmp_path / "test.csv")
    df.to_csv(csv_path, index=False)

    import os
    os.environ.setdefault("ARTIFACTS_DIR", str(tmp_path))

    from unittest.mock import patch
    with patch("app.agents.data_cleaning.agent.settings") as mock_settings:
        mock_settings.ARTIFACTS_DIR = str(tmp_path)
        state = _make_minimal_state(csv_path)
        result = run_data_cleaning(state)

    assert result["error"] is None
    assert result["cleaned_dataset_path"] is not None
    assert result["cleaning_report"] is not None
    assert len(result["agent_logs"]) > 0
