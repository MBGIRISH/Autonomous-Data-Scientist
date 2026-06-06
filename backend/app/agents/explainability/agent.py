"""Explainability Agent — SHAP and LIME for global/local feature importance and explanations."""

import pickle
from pathlib import Path

import numpy as np
import pandas as pd
import shap
from lime.lime_tabular import LimeTabularExplainer

from app.agents.state import AgentLog, PipelineState
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def _compute_shap(model, X_sample: np.ndarray, feature_names: list[str], model_name: str, charts_dir: Path) -> dict:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        # Choose explainer based on model type
        model_lower = model_name.lower()
        if any(t in model_lower for t in ("xgboost", "lightgbm", "catboost", "random_forest")):
            explainer = shap.TreeExplainer(model)
            shap_values = explainer.shap_values(X_sample)
        else:
            background = shap.sample(X_sample, min(100, len(X_sample)))
            explainer = shap.KernelExplainer(model.predict_proba if hasattr(model, "predict_proba") else model.predict, background)
            shap_values = explainer.shap_values(X_sample[:50])

        # Handle multiclass (list of arrays)
        if isinstance(shap_values, list):
            shap_arr = shap_values[1] if len(shap_values) > 1 else shap_values[0]
        else:
            shap_arr = shap_values

        # Summary plot
        summary_path = str(charts_dir / f"shap_summary_{model_name}.png")
        plt.figure(figsize=(10, 6))
        shap.summary_plot(shap_arr, X_sample, feature_names=feature_names, show=False, max_display=20)
        plt.tight_layout()
        plt.savefig(summary_path, dpi=100, bbox_inches="tight")
        plt.close()

        # Waterfall for first instance
        waterfall_path = str(charts_dir / f"shap_waterfall_{model_name}.png")
        plt.figure(figsize=(10, 6))
        shap_explanation = shap.Explanation(
            values=shap_arr[0],
            base_values=explainer.expected_value if not isinstance(explainer.expected_value, list) else explainer.expected_value[1],
            data=X_sample[0],
            feature_names=feature_names,
        )
        shap.waterfall_plot(shap_explanation, show=False, max_display=15)
        plt.tight_layout()
        plt.savefig(waterfall_path, dpi=100, bbox_inches="tight")
        plt.close()

        # Feature importance from SHAP
        mean_abs_shap = np.mean(np.abs(shap_arr), axis=0)
        feature_importance = dict(zip(feature_names, [round(float(v), 6) for v in mean_abs_shap]))
        feature_importance = dict(sorted(feature_importance.items(), key=lambda x: x[1], reverse=True))

        return {
            "summary_plot_path": summary_path,
            "waterfall_plot_path": waterfall_path,
            "feature_importance": feature_importance,
        }

    except Exception as exc:
        logger.warning("shap_failed", error=str(exc))
        return {"error": str(exc)}


def _compute_lime(model, X_train: np.ndarray, X_test_sample: np.ndarray, feature_names: list[str], problem_type: str, charts_dir: Path) -> list[dict]:
    examples = []
    try:
        mode = "classification" if problem_type == "classification" else "regression"
        predict_fn = model.predict_proba if hasattr(model, "predict_proba") and mode == "classification" else model.predict

        explainer = LimeTabularExplainer(
            training_data=X_train,
            feature_names=feature_names,
            mode=mode,
            discretize_continuous=True,
            random_state=42,
        )

        for i in range(min(3, len(X_test_sample))):
            exp = explainer.explain_instance(X_test_sample[i], predict_fn, num_features=10)
            lime_list = exp.as_list()
            examples.append({
                "instance_index": i,
                "explanation": [{
                    "feature": item[0],
                    "weight": round(float(item[1]), 6),
                } for item in lime_list],
                "prediction": float(predict_fn([X_test_sample[i]])[0] if mode == "regression" else predict_fn([X_test_sample[i]])[0].max()),
            })
    except Exception as exc:
        logger.warning("lime_failed", error=str(exc))

    return examples


def run_explainability(state: PipelineState) -> PipelineState:
    logger.info("explainability_agent_start", experiment_id=state["experiment_id"])
    logs: list[AgentLog] = list(state.get("agent_logs", []))

    try:
        problem_type = state.get("problem_type", "classification")
        target = state.get("target_column")
        best_model_id = state.get("best_model_id")
        tuned_models = state.get("tuned_models") or state.get("trained_models") or []
        feature_names = state.get("feature_names") or []

        dataset_path = state.get("engineered_dataset_path") or state.get("cleaned_dataset_path") or state["dataset_path"]
        df = pd.read_csv(dataset_path)
        X = df.drop(columns=[target]).values if target and target in df.columns else df.values

        if not feature_names:
            cols = df.drop(columns=[target]) if target and target in df.columns else df
            feature_names = cols.columns.tolist()

        # Find best model
        best_model_info = None
        for m in tuned_models:
            if m.get("model_id") == best_model_id:
                best_model_info = m
                break
        if not best_model_info and tuned_models:
            best_model_info = tuned_models[0]

        if not best_model_info:
            raise ValueError("No trained models available for explainability")

        model_path = best_model_info.get("tuned_model_path") or best_model_info.get("model_path")
        with open(model_path, "rb") as f:
            model = pickle.load(f)

        charts_dir = Path(settings.CHARTS_DIR) / state["experiment_id"]
        charts_dir.mkdir(parents=True, exist_ok=True)

        sample_size = min(500, len(X))
        X_sample = X[:sample_size]

        # SHAP
        shap_result = _compute_shap(model, X_sample, feature_names, best_model_info["name"], charts_dir)

        # LIME
        from sklearn.model_selection import train_test_split
        X_train, X_test = train_test_split(X_sample, test_size=0.2, random_state=42)
        lime_examples = _compute_lime(model, X_train, X_test[:3], feature_names, problem_type, charts_dir)

        feature_importance = shap_result.get("feature_importance", {})
        shap_summary_path = shap_result.get("summary_plot_path")

        logs.append(AgentLog(
            agent="explainability",
            status="success",
            message=f"SHAP and LIME explanations generated for model '{best_model_info['name']}'.",
            data={
                "top_features": list(feature_importance.keys())[:5],
                "lime_examples": len(lime_examples),
            },
        ))

        logger.info("explainability_done")
        return {
            **state,
            "shap_summary_path": shap_summary_path,
            "feature_importance": feature_importance,
            "lime_examples": lime_examples,
            "agent_logs": logs,
            "error": None,
        }

    except Exception as exc:
        logger.error("explainability_failed", error=str(exc))
        logs.append(AgentLog(agent="explainability", status="failed", message=str(exc), data=None))
        return {**state, "agent_logs": logs, "error": str(exc), "failed_agent": "explainability"}
