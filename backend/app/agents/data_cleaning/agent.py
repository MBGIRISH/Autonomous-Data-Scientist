"""Data Cleaning Agent — handles missing values, duplicates, outliers, and consistency."""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from app.agents.state import AgentLog, PipelineState
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def _handle_missing_values(df: pd.DataFrame, numerical_cols: list[str], categorical_cols: list[str]) -> tuple[pd.DataFrame, list[str]]:
    logs = []
    total_missing = df.isnull().sum().sum()

    for col in numerical_cols:
        miss_pct = df[col].isnull().mean()
        if miss_pct > 0.6:
            df.drop(columns=[col], inplace=True)
            logs.append(f"Dropped column '{col}' — {miss_pct:.1%} missing")
        elif miss_pct > 0:
            median_val = df[col].median()
            df[col].fillna(median_val, inplace=True)
            logs.append(f"Imputed '{col}' with median={median_val:.4f} ({miss_pct:.1%} missing)")

    for col in categorical_cols:
        if col not in df.columns:
            continue
        miss_pct = df[col].isnull().mean()
        if miss_pct > 0.6:
            df.drop(columns=[col], inplace=True)
            logs.append(f"Dropped column '{col}' — {miss_pct:.1%} missing")
        elif miss_pct > 0:
            mode_val = df[col].mode()[0] if not df[col].mode().empty else "Unknown"
            df[col].fillna(mode_val, inplace=True)
            logs.append(f"Imputed '{col}' with mode='{mode_val}' ({miss_pct:.1%} missing)")

    return df, logs


def _remove_duplicates(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    initial = len(df)
    df.drop_duplicates(inplace=True)
    removed = initial - len(df)
    logs = [f"Removed {removed} duplicate rows"] if removed > 0 else ["No duplicate rows found"]
    return df.reset_index(drop=True), logs


def _treat_outliers(df: pd.DataFrame, numerical_cols: list[str]) -> tuple[pd.DataFrame, list[str]]:
    logs = []
    for col in numerical_cols:
        if col not in df.columns:
            continue
        z_scores = np.abs(stats.zscore(df[col].dropna()))
        outlier_count = (z_scores > 3).sum()
        if outlier_count > 0:
            lower = df[col].quantile(0.01)
            upper = df[col].quantile(0.99)
            df[col] = df[col].clip(lower=lower, upper=upper)
            logs.append(f"Clipped outliers in '{col}': {outlier_count} values capped to [{lower:.4f}, {upper:.4f}]")
    return df, logs


def _check_data_types(df: pd.DataFrame, datetime_cols: list[str]) -> tuple[pd.DataFrame, list[str]]:
    logs = []
    for col in datetime_cols:
        if col in df.columns:
            try:
                df[col] = pd.to_datetime(df[col], infer_datetime_format=True)
                logs.append(f"Parsed '{col}' as datetime")
            except Exception:
                logs.append(f"Could not parse '{col}' as datetime — skipped")
    return df, logs


def run_data_cleaning(state: PipelineState) -> PipelineState:
    logger.info("data_cleaning_agent_start", experiment_id=state["experiment_id"])
    logs: list[AgentLog] = list(state.get("agent_logs", []))
    cleaning_log_entries: list[str] = []

    try:
        df = pd.read_csv(state["dataset_path"])
        initial_shape = df.shape

        numerical_cols = state.get("numerical_columns") or df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = state.get("categorical_columns") or df.select_dtypes(include=["object", "category"]).columns.tolist()
        datetime_cols = state.get("datetime_columns") or []

        target = state.get("target_column")
        if target and target in numerical_cols:
            numerical_cols = [c for c in numerical_cols if c != target]
        if target and target in categorical_cols:
            categorical_cols = [c for c in categorical_cols if c != target]

        df, dup_logs = _remove_duplicates(df)
        cleaning_log_entries.extend(dup_logs)

        df, dt_logs = _check_data_types(df, datetime_cols)
        cleaning_log_entries.extend(dt_logs)

        df, miss_logs = _handle_missing_values(df, numerical_cols, categorical_cols)
        cleaning_log_entries.extend(miss_logs)

        df, outlier_logs = _treat_outliers(df, numerical_cols)
        cleaning_log_entries.extend(outlier_logs)

        # Remove constant columns
        const_cols = [col for col in df.columns if df[col].nunique() <= 1]
        if const_cols:
            df.drop(columns=const_cols, inplace=True)
            cleaning_log_entries.append(f"Removed constant columns: {const_cols}")

        final_shape = df.shape
        cleaning_log_entries.append(
            f"Cleaning complete: {initial_shape[0]} → {final_shape[0]} rows, "
            f"{initial_shape[1]} → {final_shape[1]} columns"
        )

        # Save cleaned dataset
        artifacts_dir = Path(settings.ARTIFACTS_DIR) / state["experiment_id"]
        artifacts_dir.mkdir(parents=True, exist_ok=True)
        cleaned_path = str(artifacts_dir / "cleaned_dataset.csv")
        df.to_csv(cleaned_path, index=False)

        cleaning_report = {
            "initial_shape": list(initial_shape),
            "final_shape": list(final_shape),
            "steps": cleaning_log_entries,
            "rows_removed": initial_shape[0] - final_shape[0],
            "columns_removed": initial_shape[1] - final_shape[1],
        }

        logs.append(AgentLog(
            agent="data_cleaning",
            status="success",
            message=f"Cleaned dataset saved. {len(cleaning_log_entries)} operations performed.",
            data=cleaning_report,
        ))

        logger.info("data_cleaning_done", final_shape=final_shape)
        return {
            **state,
            "cleaned_dataset_path": cleaned_path,
            "cleaning_report": cleaning_report,
            "agent_logs": logs,
            "error": None,
        }

    except Exception as exc:
        logger.error("data_cleaning_failed", error=str(exc))
        logs.append(AgentLog(agent="data_cleaning", status="failed", message=str(exc), data=None))
        return {**state, "agent_logs": logs, "error": str(exc), "failed_agent": "data_cleaning"}
