"""Feature Engineering Agent — encoding, scaling, date extraction, text features, polynomial features."""

import pickle
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import (
    LabelEncoder,
    MinMaxScaler,
    OneHotEncoder,
    PolynomialFeatures,
    StandardScaler,
)
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer

from app.agents.state import AgentLog, PipelineState
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_MAX_OHE_CARDINALITY = 20
_MAX_TFIDF_FEATURES = 100


def _extract_datetime_features(df: pd.DataFrame, datetime_cols: list[str]) -> tuple[pd.DataFrame, list[str]]:
    new_cols = []
    for col in datetime_cols:
        if col not in df.columns:
            continue
        try:
            dt = pd.to_datetime(df[col], infer_datetime_format=True)
            df[f"{col}_year"] = dt.dt.year
            df[f"{col}_month"] = dt.dt.month
            df[f"{col}_day"] = dt.dt.day
            df[f"{col}_dayofweek"] = dt.dt.dayofweek
            df[f"{col}_quarter"] = dt.dt.quarter
            df[f"{col}_is_weekend"] = (dt.dt.dayofweek >= 5).astype(int)
            new_cols.extend([f"{col}_year", f"{col}_month", f"{col}_day",
                             f"{col}_dayofweek", f"{col}_quarter", f"{col}_is_weekend"])
            df.drop(columns=[col], inplace=True)
        except Exception:
            pass
    return df, new_cols


def _build_preprocessing_pipeline(
    numerical_cols: list[str],
    categorical_ohe_cols: list[str],
    categorical_le_cols: list[str],
) -> ColumnTransformer:
    transformers = []

    if numerical_cols:
        num_pipeline = Pipeline([("scaler", StandardScaler())])
        transformers.append(("numerical", num_pipeline, numerical_cols))

    if categorical_ohe_cols:
        ohe_pipeline = Pipeline([
            ("ohe", OneHotEncoder(handle_unknown="ignore", sparse_output=False, drop="first"))
        ])
        transformers.append(("categorical_ohe", ohe_pipeline, categorical_ohe_cols))

    if not transformers:
        # passthrough if nothing to transform
        transformers.append(("passthrough", "passthrough", numerical_cols or []))

    return ColumnTransformer(transformers=transformers, remainder="drop")


def run_feature_engineering(state: PipelineState) -> PipelineState:
    logger.info("feature_engineering_start", experiment_id=state["experiment_id"])
    logs: list[AgentLog] = list(state.get("agent_logs", []))

    try:
        dataset_path = state.get("cleaned_dataset_path") or state["dataset_path"]
        df = pd.read_csv(dataset_path)

        target = state.get("target_column")
        datetime_cols = state.get("datetime_columns") or []
        text_cols = state.get("text_columns") or []
        numerical_cols = state.get("numerical_columns") or df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = state.get("categorical_columns") or df.select_dtypes(include=["object", "category"]).columns.tolist()

        # Remove target from feature lists
        for col_list in [numerical_cols, categorical_cols, datetime_cols, text_cols]:
            if target and target in col_list:
                col_list.remove(target)

        # Extract datetime features
        df, new_dt_cols = _extract_datetime_features(df, datetime_cols)
        numerical_cols = numerical_cols + new_dt_cols

        # TF-IDF for text columns
        tfidf_cols = []
        for col in text_cols:
            if col in df.columns:
                tfidf = TfidfVectorizer(max_features=_MAX_TFIDF_FEATURES, stop_words="english")
                tfidf_matrix = tfidf.fit_transform(df[col].fillna("").astype(str))
                tfidf_df = pd.DataFrame(
                    tfidf_matrix.toarray(),
                    columns=[f"{col}_tfidf_{f}" for f in tfidf.get_feature_names_out()],
                )
                df = pd.concat([df.reset_index(drop=True), tfidf_df.reset_index(drop=True)], axis=1)
                numerical_cols.extend(tfidf_df.columns.tolist())
                tfidf_cols.extend(tfidf_df.columns.tolist())
                df.drop(columns=[col], inplace=True)

        # Split categorical into OHE vs label-encoded (high cardinality)
        categorical_ohe = [c for c in categorical_cols if c in df.columns and df[c].nunique() <= _MAX_OHE_CARDINALITY]
        categorical_le = [c for c in categorical_cols if c in df.columns and df[c].nunique() > _MAX_OHE_CARDINALITY]

        # Label encode high-cardinality categoricals in-place
        for col in categorical_le:
            le = LabelEncoder()
            df[col] = le.fit_transform(df[col].fillna("__missing__").astype(str))
            numerical_cols.append(col)

        # Refresh numerical cols (filter to existing columns)
        numerical_cols = [c for c in numerical_cols if c in df.columns]

        # Build sklearn preprocessing pipeline
        preproc = _build_preprocessing_pipeline(numerical_cols, categorical_ohe, [])
        X = df.drop(columns=[target]) if target and target in df.columns else df
        y = df[target] if target and target in df.columns else None

        X_transformed = preproc.fit_transform(X)

        # Get output column names
        try:
            feature_names = preproc.get_feature_names_out().tolist()
        except Exception:
            feature_names = [f"feature_{i}" for i in range(X_transformed.shape[1])]

        # Save engineered dataset
        artifacts_dir = Path(settings.ARTIFACTS_DIR) / state["experiment_id"]
        artifacts_dir.mkdir(parents=True, exist_ok=True)

        engineered_df = pd.DataFrame(X_transformed, columns=feature_names)
        if y is not None:
            engineered_df[target] = y.values
        engineered_path = str(artifacts_dir / "engineered_dataset.csv")
        engineered_df.to_csv(engineered_path, index=False)

        # Save preprocessing pipeline
        pipeline_path = str(artifacts_dir / "preprocessing_pipeline.pkl")
        with open(pipeline_path, "wb") as f:
            pickle.dump(preproc, f)

        logs.append(AgentLog(
            agent="feature_engineering",
            status="success",
            message=f"Engineered dataset: {X_transformed.shape[1]} features. Pipeline saved.",
            data={
                "original_features": X.shape[1],
                "engineered_features": X_transformed.shape[1],
                "tfidf_features": len(tfidf_cols),
                "datetime_features": len(new_dt_cols),
            },
        ))

        logger.info("feature_engineering_done", features=X_transformed.shape[1])
        return {
            **state,
            "engineered_dataset_path": engineered_path,
            "feature_names": feature_names,
            "preprocessing_pipeline_path": pipeline_path,
            "agent_logs": logs,
            "error": None,
        }

    except Exception as exc:
        logger.error("feature_engineering_failed", error=str(exc))
        logs.append(AgentLog(agent="feature_engineering", status="failed", message=str(exc), data=None))
        return {**state, "agent_logs": logs, "error": str(exc), "failed_agent": "feature_engineering"}
