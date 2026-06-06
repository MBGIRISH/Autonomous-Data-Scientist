"""Tests for Evaluation Agent."""

import os
import pickle
import tempfile

import numpy as np
import pandas as pd
import pytest
from sklearn.ensemble import RandomForestClassifier


def _make_eval_state(csv_path: str, model_path: str) -> dict:
    return {
        "experiment_id": "test-eval-001",
        "project_id": "test-proj-001",
        "dataset_path": csv_path,
        "target_column": "label",
        "problem_type": "classification",
        "engineered_dataset_path": csv_path,
        "cleaned_dataset_path": csv_path,
        "trained_models": [{
            "model_id": "model-001",
            "name": "random_forest",
            "model_path": model_path,
            "training_time_seconds": 1.0,
        }],
        "tuned_models": [{
            "model_id": "model-001",
            "name": "random_forest",
            "tuned_model_path": model_path,
            "model_path": model_path,
            "training_time_seconds": 1.0,
        }],
        "numerical_columns": ["x1", "x2"],
        "categorical_columns": [],
        "datetime_columns": [],
        "text_columns": [],
        "feature_names": ["x1", "x2"],
        "recommended_pipeline": None,
        "feature_columns": None,
        "selected_models": ["random_forest"],
        "evaluation_results": None,
        "best_model_id": None,
        "best_model_metrics": None,
        "eda_summary": None,
        "chart_paths": [],
        "correlation_matrix": None,
        "preprocessing_pipeline_path": None,
        "shap_summary_path": None,
        "feature_importance": None,
        "lime_examples": None,
        "report_paths": None,
        "agent_logs": [],
        "error": None,
        "failed_agent": None,
    }


def test_run_evaluation_classification(tmp_path):
    np.random.seed(42)
    X = np.random.randn(200, 2)
    y = (X[:, 0] + X[:, 1] > 0).astype(int)
    df = pd.DataFrame(X, columns=["x1", "x2"])
    df["label"] = y

    csv_path = str(tmp_path / "test.csv")
    df.to_csv(csv_path, index=False)

    model = RandomForestClassifier(n_estimators=10, random_state=42)
    model.fit(X, y)
    model_path = str(tmp_path / "model.pkl")
    with open(model_path, "wb") as f:
        pickle.dump(model, f)

    from unittest.mock import patch
    with patch("app.agents.evaluation.agent.settings") as mock_settings:
        mock_settings.CHARTS_DIR = str(tmp_path)
        from app.agents.evaluation.agent import run_evaluation
        state = _make_eval_state(csv_path, model_path)
        result = run_evaluation(state)

    assert result["error"] is None
    assert result["evaluation_results"] is not None
    assert result["best_model_id"] is not None
    assert result["best_model_metrics"] is not None
    assert "accuracy" in result["best_model_metrics"]
    assert 0 <= result["best_model_metrics"]["accuracy"] <= 1
