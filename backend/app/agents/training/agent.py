"""Training Agent — trains multiple models with cross-validation and checkpointing."""

import pickle
import time
import uuid
from pathlib import Path

import numpy as np
import pandas as pd
from catboost import CatBoostClassifier, CatBoostRegressor
from lightgbm import LGBMClassifier, LGBMRegressor
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.model_selection import StratifiedKFold, KFold, cross_validate
from sklearn.metrics import (
    accuracy_score, f1_score, precision_score, recall_score, roc_auc_score,
    mean_absolute_error, mean_squared_error, r2_score,
)
from xgboost import XGBClassifier, XGBRegressor

from app.agents.state import AgentLog, PipelineState
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_CLASSIFICATION_BUILDERS = {
    "logistic_regression": lambda: LogisticRegression(max_iter=1000, random_state=42),
    "random_forest": lambda: RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1),
    "xgboost": lambda: XGBClassifier(n_estimators=100, random_state=42, eval_metric="logloss", verbosity=0),
    "lightgbm": lambda: LGBMClassifier(n_estimators=100, random_state=42, verbosity=-1),
    "catboost": lambda: CatBoostClassifier(iterations=100, random_seed=42, verbose=0),
}

_REGRESSION_BUILDERS = {
    "linear_regression": lambda: LinearRegression(),
    "random_forest_regressor": lambda: RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1),
    "xgboost_regressor": lambda: XGBRegressor(n_estimators=100, random_state=42, verbosity=0),
    "lightgbm_regressor": lambda: LGBMRegressor(n_estimators=100, random_state=42, verbosity=-1),
    "catboost_regressor": lambda: CatBoostRegressor(iterations=100, random_seed=42, verbose=0),
}


def _get_cv_scoring(problem_type: str, n_classes: int) -> dict:
    if problem_type == "classification":
        scoring = {
            "accuracy": "accuracy",
            "f1": "f1_weighted" if n_classes > 2 else "f1",
            "precision": "precision_weighted" if n_classes > 2 else "precision",
            "recall": "recall_weighted" if n_classes > 2 else "recall",
        }
    else:
        scoring = {
            "mae": "neg_mean_absolute_error",
            "mse": "neg_mean_squared_error",
            "r2": "r2",
        }
    return scoring


def _train_model(
    model_name: str,
    model,
    X: np.ndarray,
    y: np.ndarray,
    problem_type: str,
    models_dir: Path,
) -> dict:
    start_time = time.time()
    n_classes = len(np.unique(y)) if problem_type == "classification" else 2
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42) if problem_type == "classification" else KFold(n_splits=5, shuffle=True, random_state=42)
    scoring = _get_cv_scoring(problem_type, n_classes)

    cv_results = cross_validate(model, X, y, cv=cv, scoring=scoring, return_train_score=True, n_jobs=-1)

    # Final fit on full data
    model.fit(X, y)
    elapsed = time.time() - start_time

    # Save model checkpoint
    model_id = str(uuid.uuid4())
    model_path = str(models_dir / f"{model_name}_{model_id}.pkl")
    with open(model_path, "wb") as f:
        pickle.dump(model, f)

    metrics: dict = {}
    for key, values in cv_results.items():
        if key.startswith("test_"):
            metric = key[5:]
            val = float(np.mean(np.abs(values)))
            metrics[metric] = round(val, 4)

    return {
        "model_id": model_id,
        "name": model_name,
        "model_path": model_path,
        "cv_scores": {k: [round(float(abs(v)), 4) for v in cv_results[f"test_{k}"]] for k in scoring},
        "train_metrics": metrics,
        "val_metrics": metrics,
        "training_time_seconds": round(elapsed, 2),
        "algorithm": model_name,
    }


def run_training(state: PipelineState) -> PipelineState:
    logger.info("training_agent_start", experiment_id=state["experiment_id"])
    logs: list[AgentLog] = list(state.get("agent_logs", []))

    try:
        problem_type = state.get("problem_type", "classification")
        target = state.get("target_column")
        selected_models = state.get("selected_models", [])

        dataset_path = state.get("engineered_dataset_path") or state.get("cleaned_dataset_path") or state["dataset_path"]
        df = pd.read_csv(dataset_path)

        if not target or target not in df.columns:
            raise ValueError(f"Target column '{target}' not found in dataset")

        X = df.drop(columns=[target]).values
        y = df[target].values

        # Encode string labels
        if problem_type == "classification" and y.dtype == object:
            from sklearn.preprocessing import LabelEncoder
            le = LabelEncoder()
            y = le.fit_transform(y)

        models_dir = Path(settings.MODELS_DIR) / state["experiment_id"]
        models_dir.mkdir(parents=True, exist_ok=True)

        builders = _CLASSIFICATION_BUILDERS if problem_type == "classification" else _REGRESSION_BUILDERS
        trained_models = []

        for model_name in selected_models:
            if model_name not in builders:
                logger.warning("unknown_model", name=model_name)
                continue

            logger.info("training_model", model=model_name)
            try:
                model = builders[model_name]()
                result = _train_model(model_name, model, X, y, problem_type, models_dir)
                trained_models.append(result)
                logger.info("model_trained", model=model_name, time=result["training_time_seconds"])
            except Exception as model_exc:
                logger.error("model_train_failed", model=model_name, error=str(model_exc))
                trained_models.append({"name": model_name, "error": str(model_exc)})

        logs.append(AgentLog(
            agent="training",
            status="success",
            message=f"Trained {len([m for m in trained_models if 'error' not in m])}/{len(selected_models)} models.",
            data={"trained_count": len(trained_models)},
        ))

        logger.info("training_done", models=len(trained_models))
        return {
            **state,
            "trained_models": trained_models,
            "agent_logs": logs,
            "error": None,
        }

    except Exception as exc:
        logger.error("training_agent_failed", error=str(exc))
        logs.append(AgentLog(agent="training", status="failed", message=str(exc), data=None))
        return {**state, "agent_logs": logs, "error": str(exc), "failed_agent": "training"}
