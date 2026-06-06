"""Evaluation Agent — computes full metrics, generates comparison dashboards."""

import pickle
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from sklearn.metrics import (
    accuracy_score, classification_report, confusion_matrix,
    f1_score, mean_absolute_error, mean_squared_error,
    precision_score, r2_score, recall_score, roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelBinarizer

from app.agents.state import AgentLog, PipelineState
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def _evaluate_classification(model, X_test: np.ndarray, y_test: np.ndarray) -> dict:
    y_pred = model.predict(X_test)
    n_classes = len(np.unique(y_test))
    metrics = {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "f1_weighted": round(float(f1_score(y_test, y_pred, average="weighted", zero_division=0)), 4),
        "precision_weighted": round(float(precision_score(y_test, y_pred, average="weighted", zero_division=0)), 4),
        "recall_weighted": round(float(recall_score(y_test, y_pred, average="weighted", zero_division=0)), 4),
    }
    if n_classes == 2 and hasattr(model, "predict_proba"):
        y_proba = model.predict_proba(X_test)[:, 1]
        metrics["roc_auc"] = round(float(roc_auc_score(y_test, y_proba)), 4)
    elif n_classes > 2 and hasattr(model, "predict_proba"):
        y_proba = model.predict_proba(X_test)
        try:
            metrics["roc_auc"] = round(float(roc_auc_score(y_test, y_proba, multi_class="ovr", average="weighted")), 4)
        except Exception:
            pass
    return metrics


def _evaluate_regression(model, X_test: np.ndarray, y_test: np.ndarray) -> dict:
    y_pred = model.predict(X_test)
    mse = mean_squared_error(y_test, y_pred)
    return {
        "mae": round(float(mean_absolute_error(y_test, y_pred)), 4),
        "mse": round(float(mse), 4),
        "rmse": round(float(np.sqrt(mse)), 4),
        "r2": round(float(r2_score(y_test, y_pred)), 4),
    }


def _confusion_matrix_chart(model, X_test: np.ndarray, y_test: np.ndarray, model_name: str, charts_dir: Path) -> str:
    y_pred = model.predict(X_test)
    labels = sorted(list(np.unique(y_test)))
    cm = confusion_matrix(y_test, y_pred, labels=labels)
    fig = px.imshow(
        cm,
        text_auto=True,
        labels=dict(x="Predicted", y="Actual"),
        x=[str(l) for l in labels],
        y=[str(l) for l in labels],
        title=f"Confusion Matrix — {model_name}",
        color_continuous_scale="Blues",
    )
    fig.update_layout(template="plotly_dark")
    path = str(charts_dir / f"confusion_matrix_{model_name}.html")
    fig.write_html(path)
    return path


def _model_comparison_chart(results: list[dict], problem_type: str, charts_dir: Path) -> str:
    primary_metric = "accuracy" if problem_type == "classification" else "r2"
    data = []
    for r in results:
        if "test_metrics" in r and r["test_metrics"]:
            data.append({
                "Model": r["name"],
                primary_metric: r["test_metrics"].get(primary_metric, 0),
            })

    if not data:
        return ""

    df_chart = pd.DataFrame(data).sort_values(primary_metric, ascending=False)
    fig = px.bar(
        df_chart,
        x="Model",
        y=primary_metric,
        title=f"Model Comparison — {primary_metric.upper()}",
        color=primary_metric,
        color_continuous_scale="Viridis",
        text_auto=".3f",
    )
    fig.update_layout(template="plotly_dark", height=450)
    path = str(charts_dir / "model_comparison.html")
    fig.write_html(path)
    return path


def run_evaluation(state: PipelineState) -> PipelineState:
    logger.info("evaluation_agent_start", experiment_id=state["experiment_id"])
    logs: list[AgentLog] = list(state.get("agent_logs", []))

    try:
        problem_type = state.get("problem_type", "classification")
        target = state.get("target_column")
        tuned_models = state.get("tuned_models") or state.get("trained_models") or []

        dataset_path = state.get("engineered_dataset_path") or state.get("cleaned_dataset_path") or state["dataset_path"]
        df = pd.read_csv(dataset_path)

        X = df.drop(columns=[target]).values if target else df.values
        y = df[target].values if target else None

        if problem_type == "classification" and y is not None and y.dtype == object:
            from sklearn.preprocessing import LabelEncoder
            y = LabelEncoder().fit_transform(y)

        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

        charts_dir = Path(settings.CHARTS_DIR) / state["experiment_id"]
        charts_dir.mkdir(parents=True, exist_ok=True)

        evaluation_results = []
        best_score = -np.inf
        best_model_id = None
        best_model_metrics = None

        primary_metric = "accuracy" if problem_type == "classification" else "r2"

        for model_info in tuned_models:
            if "error" in model_info and "tuned_model_path" not in model_info:
                evaluation_results.append({**model_info, "test_metrics": None})
                continue

            model_path = model_info.get("tuned_model_path") or model_info.get("model_path")
            if not model_path or not Path(model_path).exists():
                continue

            try:
                with open(model_path, "rb") as f:
                    model = pickle.load(f)

                if problem_type == "classification":
                    metrics = _evaluate_classification(model, X_test, y_test)
                    _confusion_matrix_chart(model, X_test, y_test, model_info["name"], charts_dir)
                else:
                    metrics = _evaluate_regression(model, X_test, y_test)

                score = metrics.get(primary_metric, 0)
                if score > best_score:
                    best_score = score
                    best_model_id = model_info.get("model_id")
                    best_model_metrics = metrics

                evaluation_results.append({**model_info, "test_metrics": metrics})
                logger.info("model_evaluated", model=model_info["name"], score=score)

            except Exception as eval_exc:
                logger.error("eval_failed", model=model_info.get("name"), error=str(eval_exc))
                evaluation_results.append({**model_info, "test_metrics": None, "eval_error": str(eval_exc)})

        comparison_path = _model_comparison_chart(evaluation_results, problem_type, charts_dir)

        eval_summary = {
            "results": [
                {k: v for k, v in r.items() if k != "tuned_model"}
                for r in evaluation_results
            ],
            "best_model_id": best_model_id,
            "best_model_metrics": best_model_metrics,
            "comparison_chart_path": comparison_path,
            "primary_metric": primary_metric,
        }

        logs.append(AgentLog(
            agent="evaluation",
            status="success",
            message=f"Evaluated {len(evaluation_results)} models. Best {primary_metric}: {round(best_score, 4)}",
            data={"best_model_id": best_model_id, "best_score": round(best_score, 4)},
        ))

        logger.info("evaluation_done", best_model=best_model_id, best_score=best_score)
        return {
            **state,
            "evaluation_results": eval_summary,
            "best_model_id": best_model_id,
            "best_model_metrics": best_model_metrics,
            "agent_logs": logs,
            "error": None,
        }

    except Exception as exc:
        logger.error("evaluation_failed", error=str(exc))
        logs.append(AgentLog(agent="evaluation", status="failed", message=str(exc), data=None))
        return {**state, "agent_logs": logs, "error": str(exc), "failed_agent": "evaluation"}
