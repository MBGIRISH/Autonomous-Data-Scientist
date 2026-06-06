"""EDA Agent — generates statistics, correlation matrices, histograms, box plots, and distributions."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from app.agents.state import AgentLog, PipelineState
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def _generate_summary_stats(df: pd.DataFrame) -> dict:
    desc = df.describe(include="all").fillna("").astype(str).to_dict()
    return {
        "shape": list(df.shape),
        "dtypes": df.dtypes.astype(str).to_dict(),
        "missing": df.isnull().sum().to_dict(),
        "missing_pct": (df.isnull().mean() * 100).round(2).to_dict(),
        "cardinality": df.nunique().to_dict(),
        "describe": desc,
    }


def _save_chart(fig: go.Figure, path: Path) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.write_html(str(path))
    return str(path)


def _correlation_heatmap(df: pd.DataFrame, charts_dir: Path) -> str | None:
    num_df = df.select_dtypes(include=[np.number])
    if num_df.shape[1] < 2:
        return None
    corr = num_df.corr().round(4)
    fig = px.imshow(
        corr,
        text_auto=True,
        aspect="auto",
        title="Correlation Matrix",
        color_continuous_scale="RdBu_r",
        zmin=-1,
        zmax=1,
    )
    fig.update_layout(template="plotly_dark", height=600)
    return _save_chart(fig, charts_dir / "correlation_matrix.html")


def _distribution_charts(df: pd.DataFrame, numerical_cols: list[str], charts_dir: Path) -> list[str]:
    paths = []
    cols_to_plot = numerical_cols[:12]  # cap to avoid huge files
    if not cols_to_plot:
        return paths

    n_cols = min(3, len(cols_to_plot))
    n_rows = (len(cols_to_plot) + n_cols - 1) // n_cols

    fig = make_subplots(rows=n_rows, cols=n_cols, subplot_titles=cols_to_plot)
    for idx, col in enumerate(cols_to_plot):
        row, col_pos = divmod(idx, n_cols)
        trace = go.Histogram(x=df[col].dropna(), name=col, showlegend=False, nbinsx=40)
        fig.add_trace(trace, row=row + 1, col=col_pos + 1)

    fig.update_layout(template="plotly_dark", title="Feature Distributions", height=300 * n_rows)
    path = _save_chart(fig, charts_dir / "distributions.html")
    paths.append(path)
    return paths


def _box_plots(df: pd.DataFrame, numerical_cols: list[str], target: str | None, charts_dir: Path) -> list[str]:
    paths = []
    cols_to_plot = numerical_cols[:8]
    if not cols_to_plot:
        return paths

    if target and target in df.columns and df[target].nunique() <= 10:
        fig = px.box(df, y=cols_to_plot[0], color=target, title=f"Box Plot: {cols_to_plot[0]} by {target}")
    else:
        fig = go.Figure()
        for col in cols_to_plot:
            fig.add_trace(go.Box(y=df[col].dropna(), name=col, boxmean=True))
        fig.update_layout(title="Box Plots — Numerical Features")

    fig.update_layout(template="plotly_dark", height=500)
    path = _save_chart(fig, charts_dir / "box_plots.html")
    paths.append(path)
    return paths


def _target_analysis(df: pd.DataFrame, target: str, problem_type: str | None, charts_dir: Path) -> str | None:
    if target not in df.columns:
        return None

    if problem_type == "classification" or df[target].nunique() <= 20:
        value_counts = df[target].value_counts().reset_index()
        value_counts.columns = [target, "count"]
        fig = px.bar(value_counts, x=target, y="count", title=f"Target Distribution: {target}", color="count")
    else:
        fig = px.histogram(df, x=target, nbins=50, title=f"Target Distribution: {target}")

    fig.update_layout(template="plotly_dark", height=400)
    return _save_chart(fig, charts_dir / "target_distribution.html")


def _missing_value_chart(df: pd.DataFrame, charts_dir: Path) -> str | None:
    missing = df.isnull().sum()
    missing = missing[missing > 0].sort_values(ascending=True)
    if missing.empty:
        return None

    fig = px.bar(
        x=missing.values,
        y=missing.index,
        orientation="h",
        title="Missing Values by Column",
        labels={"x": "Missing Count", "y": "Column"},
        color=missing.values,
        color_continuous_scale="Reds",
    )
    fig.update_layout(template="plotly_dark", height=max(300, 30 * len(missing)))
    return _save_chart(fig, charts_dir / "missing_values.html")


def run_eda(state: PipelineState) -> PipelineState:
    logger.info("eda_agent_start", experiment_id=state["experiment_id"])
    logs: list[AgentLog] = list(state.get("agent_logs", []))

    try:
        dataset_path = state.get("cleaned_dataset_path") or state["dataset_path"]
        df = pd.read_csv(dataset_path)
        target = state.get("target_column")
        problem_type = state.get("problem_type")
        numerical_cols = state.get("numerical_columns") or df.select_dtypes(include=[np.number]).columns.tolist()

        charts_dir = Path(settings.CHARTS_DIR) / state["experiment_id"]
        charts_dir.mkdir(parents=True, exist_ok=True)

        summary = _generate_summary_stats(df)
        chart_paths = []

        # Correlation heatmap
        corr_path = _correlation_heatmap(df, charts_dir)
        if corr_path:
            chart_paths.append(corr_path)

        # Distributions
        dist_paths = _distribution_charts(df, numerical_cols, charts_dir)
        chart_paths.extend(dist_paths)

        # Box plots
        box_paths = _box_plots(df, numerical_cols, target, charts_dir)
        chart_paths.extend(box_paths)

        # Target analysis
        if target:
            target_path = _target_analysis(df, target, problem_type, charts_dir)
            if target_path:
                chart_paths.append(target_path)

        # Missing value chart
        miss_path = _missing_value_chart(df, charts_dir)
        if miss_path:
            chart_paths.append(miss_path)

        # Correlation matrix as data (for frontend table)
        num_df = df.select_dtypes(include=[np.number])
        corr_matrix = num_df.corr().fillna(0).values.tolist() if num_df.shape[1] > 1 else []

        eda_summary = {
            **summary,
            "chart_paths": chart_paths,
            "correlation_columns": num_df.columns.tolist(),
            "insights": _generate_insights(df, numerical_cols, target),
        }

        logs.append(AgentLog(
            agent="eda",
            status="success",
            message=f"EDA complete. Generated {len(chart_paths)} charts.",
            data={"chart_count": len(chart_paths)},
        ))

        logger.info("eda_agent_done", charts=len(chart_paths))
        return {
            **state,
            "eda_summary": eda_summary,
            "chart_paths": chart_paths,
            "correlation_matrix": corr_matrix,
            "agent_logs": logs,
            "error": None,
        }

    except Exception as exc:
        logger.error("eda_agent_failed", error=str(exc))
        logs.append(AgentLog(agent="eda", status="failed", message=str(exc), data=None))
        return {**state, "agent_logs": logs, "error": str(exc), "failed_agent": "eda"}


def _generate_insights(df: pd.DataFrame, numerical_cols: list[str], target: str | None) -> list[str]:
    insights = []
    miss_pct = df.isnull().mean()
    high_miss = miss_pct[miss_pct > 0.3].index.tolist()
    if high_miss:
        insights.append(f"High missingness (>30%) detected in: {', '.join(high_miss)}")

    num_df = df[numerical_cols].select_dtypes(include=[np.number])
    if num_df.shape[1] >= 2:
        corr = num_df.corr().abs()
        np.fill_diagonal(corr.values, 0)
        high_corr = [(c1, c2, round(corr.loc[c1, c2], 2))
                     for c1 in corr.columns for c2 in corr.columns
                     if c1 < c2 and corr.loc[c1, c2] > 0.9]
        if high_corr:
            pairs = ", ".join(f"{a}/{b}({v})" for a, b, v in high_corr[:3])
            insights.append(f"Highly correlated feature pairs (r>0.9): {pairs}")

    const_cols = [c for c in df.columns if df[c].nunique() <= 1]
    if const_cols:
        insights.append(f"Constant (zero variance) columns detected: {', '.join(const_cols)}")

    if target and target in df.columns:
        if df[target].dtype in [np.int64, np.float64]:
            skew = df[target].skew()
            if abs(skew) > 1:
                insights.append(f"Target column '{target}' is {'positively' if skew > 0 else 'negatively'} skewed (skewness={skew:.2f})")

    if not insights:
        insights.append("Dataset appears clean with no major structural issues detected.")

    return insights
