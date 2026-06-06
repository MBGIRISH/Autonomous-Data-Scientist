"""Hyperparameter Optimization Agent — uses Optuna to tune models."""

import pickle
from pathlib import Path
from typing import Any

import numpy as np
import optuna
import pandas as pd
from catboost import CatBoostClassifier, CatBoostRegressor
from lightgbm import LGBMClassifier, LGBMRegressor
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, mean_squared_error, r2_score
from sklearn.model_selection import cross_val_score
from xgboost import XGBClassifier, XGBRegressor

from app.agents.state import AgentLog, PipelineState
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)
optuna.logging.set_verbosity(optuna.logging.WARNING)


def _get_search_space(trial: optuna.Trial, model_name: str, problem_type: str) -> dict[str, Any]:
    if model_name in ("xgboost", "xgboost_regressor"):
        return {
            "n_estimators": trial.suggest_int("n_estimators", 50, 500),
            "max_depth": trial.suggest_int("max_depth", 3, 10),
            "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.3, log=True),
            "subsample": trial.suggest_float("subsample", 0.6, 1.0),
            "colsample_bytree": trial.suggest_float("colsample_bytree", 0.6, 1.0),
            "reg_alpha": trial.suggest_float("reg_alpha", 1e-8, 10.0, log=True),
            "reg_lambda": trial.suggest_float("reg_lambda", 1e-8, 10.0, log=True),
        }
    elif model_name in ("lightgbm", "lightgbm_regressor"):
        return {
            "n_estimators": trial.suggest_int("n_estimators", 50, 500),
            "max_depth": trial.suggest_int("max_depth", 3, 12),
            "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.3, log=True),
            "num_leaves": trial.suggest_int("num_leaves", 20, 300),
            "subsample": trial.suggest_float("subsample", 0.6, 1.0),
            "colsample_bytree": trial.suggest_float("colsample_bytree", 0.6, 1.0),
            "reg_alpha": trial.suggest_float("reg_alpha", 1e-8, 10.0, log=True),
            "reg_lambda": trial.suggest_float("reg_lambda", 1e-8, 10.0, log=True),
        }
    elif model_name in ("catboost", "catboost_regressor"):
        return {
            "iterations": trial.suggest_int("iterations", 50, 400),
            "depth": trial.suggest_int("depth", 4, 10),
            "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.3, log=True),
            "l2_leaf_reg": trial.suggest_float("l2_leaf_reg", 1e-3, 10.0, log=True),
        }
    elif model_name in ("random_forest", "random_forest_regressor"):
        return {
            "n_estimators": trial.suggest_int("n_estimators", 50, 400),
            "max_depth": trial.suggest_int("max_depth", 3, 20),
            "min_samples_split": trial.suggest_int("min_samples_split", 2, 20),
            "min_samples_leaf": trial.suggest_int("min_samples_leaf", 1, 10),
            "max_features": trial.suggest_categorical("max_features", ["sqrt", "log2", None]),
        }
    elif model_name == "logistic_regression":
        return {
            "C": trial.suggest_float("C", 1e-4, 100.0, log=True),
            "solver": trial.suggest_categorical("solver", ["lbfgs", "saga"]),
        }
    return {}


def _build_model(model_name: str, params: dict, problem_type: str):
    builders = {
        "xgboost": lambda p: XGBClassifier(**p, random_state=42, eval_metric="logloss", verbosity=0),
        "lightgbm": lambda p: LGBMClassifier(**p, random_state=42, verbosity=-1),
        "catboost": lambda p: CatBoostClassifier(**p, random_seed=42, verbose=0),
        "random_forest": lambda p: RandomForestClassifier(**p, random_state=42, n_jobs=-1),
        "logistic_regression": lambda p: LogisticRegression(**p, max_iter=1000, random_state=42),
        "xgboost_regressor": lambda p: XGBRegressor(**p, random_state=42, verbosity=0),
        "lightgbm_regressor": lambda p: LGBMRegressor(**p, random_state=42, verbosity=-1),
        "catboost_regressor": lambda p: CatBoostRegressor(**p, random_seed=42, verbose=0),
        "random_forest_regressor": lambda p: RandomForestRegressor(**p, random_state=42, n_jobs=-1),
    }
    builder = builders.get(model_name)
    if not builder:
        return None
    return builder(params)


def _tune_model(model_name: str, X: np.ndarray, y: np.ndarray, problem_type: str, n_trials: int = 30) -> dict:
    study_name = f"{model_name}_study"
    scoring = "f1_weighted" if problem_type == "classification" else "neg_root_mean_squared_error"
    direction = "maximize"

    def objective(trial: optuna.Trial) -> float:
        params = _get_search_space(trial, model_name, problem_type)
        model = _build_model(model_name, params, problem_type)
        if model is None:
            return float("-inf")
        try:
            scores = cross_val_score(model, X, y, cv=3, scoring=scoring, n_jobs=-1)
            return float(np.mean(scores))
        except Exception:
            return float("-inf")

    study = optuna.create_study(direction=direction, study_name=study_name)
    study.optimize(objective, n_trials=n_trials, show_progress_bar=False)

    best_params = study.best_params
    best_model = _build_model(model_name, best_params, problem_type)
    if best_model:
        best_model.fit(X, y)

    return {
        "best_params": best_params,
        "best_value": round(study.best_value, 4),
        "n_trials": len(study.trials),
        "study_name": study_name,
        "tuned_model": best_model,
    }


def run_hyperparameter_optimization(state: PipelineState) -> PipelineState:
    logger.info("hpo_agent_start", experiment_id=state["experiment_id"])
    logs: list[AgentLog] = list(state.get("agent_logs", []))

    try:
        problem_type = state.get("problem_type", "classification")
        target = state.get("target_column")
        trained_models = state.get("trained_models") or []

        dataset_path = state.get("engineered_dataset_path") or state.get("cleaned_dataset_path") or state["dataset_path"]
        df = pd.read_csv(dataset_path)

        X = df.drop(columns=[target]).values if target else df.values
        y = df[target].values if target else None

        if problem_type == "classification" and y is not None and y.dtype == object:
            from sklearn.preprocessing import LabelEncoder
            y = LabelEncoder().fit_transform(y)

        models_dir = Path(settings.MODELS_DIR) / state["experiment_id"]
        models_dir.mkdir(parents=True, exist_ok=True)

        tuned_models = []
        for model_info in trained_models:
            if "error" in model_info:
                tuned_models.append(model_info)
                continue

            model_name = model_info["name"]
            logger.info("tuning_model", model=model_name)
            try:
                tune_result = _tune_model(model_name, X, y, problem_type, n_trials=25)
                tuned_model = tune_result.pop("tuned_model")

                # Save tuned model
                tuned_path = str(models_dir / f"{model_name}_tuned_{model_info['model_id']}.pkl")
                with open(tuned_path, "wb") as f:
                    pickle.dump(tuned_model, f)

                tuned_models.append({
                    **model_info,
                    "best_hyperparameters": tune_result["best_params"],
                    "tuned_model_path": tuned_path,
                    "optuna_result": {k: v for k, v in tune_result.items() if k != "tuned_model"},
                })
                logger.info("model_tuned", model=model_name, best_value=tune_result["best_value"])
            except Exception as tune_exc:
                logger.error("tuning_failed", model=model_name, error=str(tune_exc))
                tuned_models.append({**model_info, "tuning_error": str(tune_exc)})

        logs.append(AgentLog(
            agent="hyperparameter_optimization",
            status="success",
            message=f"HPO complete for {len([m for m in tuned_models if 'best_hyperparameters' in m])} models.",
            data={"tuned_count": len(tuned_models)},
        ))

        logger.info("hpo_done", models=len(tuned_models))
        return {
            **state,
            "tuned_models": tuned_models,
            "agent_logs": logs,
            "error": None,
        }

    except Exception as exc:
        logger.error("hpo_agent_failed", error=str(exc))
        logs.append(AgentLog(agent="hyperparameter_optimization", status="failed", message=str(exc), data=None))
        return {**state, "agent_logs": logs, "error": str(exc), "failed_agent": "hyperparameter_optimization"}
