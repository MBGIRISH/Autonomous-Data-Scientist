"""Report Generation Agent — produces PDF, HTML, and Markdown reports."""

from datetime import datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.agents.state import AgentLog, PipelineState
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_REPORT_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{{ title }}</title>
<style>
  :root { --primary: #6366f1; --bg: #0f172a; --surface: #1e293b; --text: #e2e8f0; --muted: #94a3b8; --border: #334155; }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: 'Segoe UI', system-ui, sans-serif; background: var(--bg); color: var(--text); padding: 2rem; }
  h1 { font-size: 2rem; color: var(--primary); margin-bottom: 0.5rem; }
  h2 { font-size: 1.4rem; color: var(--primary); margin: 2rem 0 1rem; border-bottom: 1px solid var(--border); padding-bottom: 0.5rem; }
  h3 { font-size: 1.1rem; color: var(--text); margin: 1.2rem 0 0.6rem; }
  .meta { color: var(--muted); font-size: 0.9rem; margin-bottom: 2rem; }
  .card { background: var(--surface); border: 1px solid var(--border); border-radius: 0.75rem; padding: 1.5rem; margin: 1rem 0; }
  .metric-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 1rem; margin: 1rem 0; }
  .metric { background: var(--surface); border: 1px solid var(--border); border-radius: 0.5rem; padding: 1rem; text-align: center; }
  .metric-value { font-size: 2rem; font-weight: 700; color: var(--primary); }
  .metric-label { font-size: 0.85rem; color: var(--muted); margin-top: 0.25rem; }
  table { width: 100%; border-collapse: collapse; margin: 1rem 0; }
  th { background: var(--surface); padding: 0.75rem 1rem; text-align: left; color: var(--muted); font-size: 0.85rem; border-bottom: 1px solid var(--border); }
  td { padding: 0.75rem 1rem; border-bottom: 1px solid var(--border); font-size: 0.9rem; }
  tr:hover td { background: rgba(99,102,241,0.05); }
  .badge { display: inline-block; padding: 0.2rem 0.6rem; border-radius: 9999px; font-size: 0.75rem; font-weight: 600; }
  .badge-primary { background: rgba(99,102,241,0.2); color: #818cf8; }
  .badge-success { background: rgba(34,197,94,0.2); color: #4ade80; }
  .insight-list { list-style: none; }
  .insight-list li { padding: 0.6rem 0; border-bottom: 1px solid var(--border); display: flex; align-items: flex-start; gap: 0.5rem; }
  .insight-list li::before { content: "→"; color: var(--primary); font-weight: 700; }
</style>
</head>
<body>
<h1>{{ title }}</h1>
<p class="meta">Generated: {{ generated_at }} | Project: {{ project_id }}</p>

<h2>Executive Summary</h2>
<div class="card">
  <p>This report summarises the autonomous data science pipeline run for your dataset.
     The system detected a <strong>{{ problem_type }}</strong> problem with target column
     <strong>{{ target_column }}</strong>.</p>
  {% if best_model %}
  <p style="margin-top:1rem;">Best model: <strong>{{ best_model.name }}</strong> with
    {% for k, v in best_model.metrics.items() %}<strong>{{ k }}</strong>={{ v }}{% if not loop.last %}, {% endif %}{% endfor %}.
  </p>
  {% endif %}
</div>

<h2>Dataset Overview</h2>
{% if dataset_stats %}
<div class="metric-grid">
  <div class="metric"><div class="metric-value">{{ dataset_stats.rows }}</div><div class="metric-label">Rows</div></div>
  <div class="metric"><div class="metric-value">{{ dataset_stats.columns }}</div><div class="metric-label">Columns</div></div>
  <div class="metric"><div class="metric-value">{{ dataset_stats.missing_pct }}%</div><div class="metric-label">Missing Values</div></div>
  <div class="metric"><div class="metric-value">{{ dataset_stats.num_features }}</div><div class="metric-label">Numeric Features</div></div>
</div>
{% endif %}

{% if cleaning_report %}
<h3>Data Cleaning Summary</h3>
<div class="card">
  <p>Rows removed: {{ cleaning_report.rows_removed }} | Columns removed: {{ cleaning_report.columns_removed }}</p>
  <ul style="margin-top:0.75rem; padding-left:1.5rem;">
    {% for step in cleaning_report.steps[:10] %}
    <li style="margin-bottom:0.3rem; font-size:0.9rem;">{{ step }}</li>
    {% endfor %}
  </ul>
</div>
{% endif %}

{% if eda_insights %}
<h2>EDA Insights</h2>
<ul class="insight-list">
  {% for insight in eda_insights %}
  <li>{{ insight }}</li>
  {% endfor %}
</ul>
{% endif %}

{% if model_results %}
<h2>Model Comparison</h2>
<table>
  <thead>
    <tr>
      <th>Model</th>
      {% for metric in metric_headers %}<th>{{ metric }}</th>{% endfor %}
      <th>Training Time</th>
    </tr>
  </thead>
  <tbody>
    {% for r in model_results %}
    <tr>
      <td>
        {{ r.name }}
        {% if r.is_best %}<span class="badge badge-success" style="margin-left:0.5rem;">Best</span>{% endif %}
      </td>
      {% for metric in metric_headers %}
      <td>{{ r.metrics.get(metric, '-') }}</td>
      {% endfor %}
      <td>{{ r.training_time }}s</td>
    </tr>
    {% endfor %}
  </tbody>
</table>
{% endif %}

{% if feature_importance %}
<h2>Top Feature Importance (SHAP)</h2>
<table>
  <thead><tr><th>Feature</th><th>SHAP Value</th></tr></thead>
  <tbody>
    {% for feat, val in feature_importance.items() | list %}
    <tr><td>{{ feat }}</td><td>{{ val }}</td></tr>
    {% endfor %}
  </tbody>
</table>
{% endif %}

{% if recommendations %}
<h2>Recommendations</h2>
<ul class="insight-list">
  {% for rec in recommendations %}
  <li>{{ rec }}</li>
  {% endfor %}
</ul>
{% endif %}

<footer style="margin-top:3rem; padding-top:1rem; border-top:1px solid var(--border); color:var(--muted); font-size:0.8rem;">
  Generated by Autonomous Data Scientist | Powered by LangGraph + Gemini
</footer>
</body>
</html>
"""


def _build_recommendations(state: PipelineState) -> list[str]:
    recs = []
    problem_type = state.get("problem_type", "")
    best_metrics = state.get("best_model_metrics") or {}
    feature_importance = state.get("feature_importance") or {}

    if problem_type == "classification":
        acc = best_metrics.get("accuracy", 0)
        if acc < 0.7:
            recs.append("Model accuracy is below 70%. Consider collecting more data or trying deep learning models.")
        elif acc > 0.99:
            recs.append("Very high accuracy — verify there is no data leakage or label imbalance.")
    elif problem_type == "regression":
        r2 = best_metrics.get("r2", 0)
        if r2 < 0.6:
            recs.append("R² score below 0.6. Consider adding more relevant features or trying non-linear models.")

    if feature_importance:
        top_features = list(feature_importance.keys())[:3]
        recs.append(f"Focus on top features for domain insights: {', '.join(top_features)}")

    cleaning = state.get("cleaning_report") or {}
    if cleaning.get("rows_removed", 0) > 0:
        recs.append(f"Investigate root causes of {cleaning['rows_removed']} removed rows to improve data quality.")

    if not recs:
        recs.append("Pipeline completed successfully. Deploy the best model via the model registry.")

    return recs


def run_report_generation(state: PipelineState) -> PipelineState:
    logger.info("report_generation_start", experiment_id=state["experiment_id"])
    logs: list[AgentLog] = list(state.get("agent_logs", []))

    try:
        reports_dir = Path(settings.REPORTS_DIR) / state["experiment_id"]
        reports_dir.mkdir(parents=True, exist_ok=True)

        # Build template data
        eval_results = state.get("evaluation_results") or {}
        model_results_raw = eval_results.get("results", [])
        best_model_id = state.get("best_model_id")
        primary_metric = eval_results.get("primary_metric", "accuracy")

        model_results = []
        metric_headers_set = set()
        for r in model_results_raw:
            if not r.get("test_metrics"):
                continue
            metric_headers_set.update(r["test_metrics"].keys())
            model_results.append({
                "name": r.get("name", "unknown"),
                "metrics": r["test_metrics"],
                "training_time": r.get("training_time_seconds", 0),
                "is_best": r.get("model_id") == best_model_id,
            })
        metric_headers = sorted(metric_headers_set)

        best_model = None
        best_metrics = state.get("best_model_metrics")
        if best_metrics:
            best_name = next((r["name"] for r in model_results if r["is_best"]), "best_model")
            best_model = {"name": best_name, "metrics": best_metrics}

        eda_summary = state.get("eda_summary") or {}
        shape = eda_summary.get("shape", [0, 0])
        missing_vals = eda_summary.get("missing") or {}
        total_vals = shape[0] * shape[1] if shape[0] and shape[1] else 1
        missing_count = sum(missing_vals.values())
        missing_pct = round(100 * missing_count / max(total_vals, 1), 1)
        num_features = len([k for k, v in (eda_summary.get("dtypes") or {}).items() if "int" in v or "float" in v])

        template_data = {
            "title": f"Autonomous DS Report — {state['experiment_id'][:8]}",
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M UTC"),
            "project_id": state["project_id"],
            "problem_type": state.get("problem_type", "Unknown"),
            "target_column": state.get("target_column", "Unknown"),
            "best_model": best_model,
            "dataset_stats": {
                "rows": shape[0],
                "columns": shape[1],
                "missing_pct": missing_pct,
                "num_features": num_features,
            },
            "cleaning_report": state.get("cleaning_report"),
            "eda_insights": (eda_summary.get("insights") or []),
            "model_results": model_results,
            "metric_headers": metric_headers,
            "feature_importance": dict(list((state.get("feature_importance") or {}).items())[:15]),
            "recommendations": _build_recommendations(state),
        }

        # Render HTML
        from jinja2 import Environment
        env = Environment()
        tmpl = env.from_string(_REPORT_TEMPLATE)
        html_content = tmpl.render(**template_data)

        html_path = str(reports_dir / "report.html")
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html_content)

        # Markdown report
        md_lines = [
            f"# {template_data['title']}",
            f"**Generated:** {template_data['generated_at']}",
            "",
            "## Executive Summary",
            f"- Problem type: **{template_data['problem_type']}**",
            f"- Target column: **{template_data['target_column']}**",
        ]
        if best_model:
            md_lines.append(f"- Best model: **{best_model['name']}**")

        md_lines += ["", "## Dataset Overview"]
        stats = template_data["dataset_stats"]
        md_lines += [f"| Metric | Value |", "|---|---|",
                     f"| Rows | {stats['rows']} |",
                     f"| Columns | {stats['columns']} |",
                     f"| Missing % | {stats['missing_pct']} |"]

        md_lines += ["", "## Model Comparison", f"| Model | {' | '.join(metric_headers)} |",
                     f"|{'|'.join(['---'] * (len(metric_headers) + 1))}|"]
        for r in model_results:
            best_tag = " *(best)*" if r["is_best"] else ""
            metric_vals = " | ".join(str(r["metrics"].get(m, "-")) for m in metric_headers)
            md_lines.append(f"| {r['name']}{best_tag} | {metric_vals} |")

        md_lines += ["", "## Recommendations"]
        for rec in template_data["recommendations"]:
            md_lines.append(f"- {rec}")

        md_path = str(reports_dir / "report.md")
        with open(md_path, "w", encoding="utf-8") as f:
            f.write("\n".join(md_lines))

        report_paths = {"html": html_path, "markdown": md_path}

        logs.append(AgentLog(
            agent="report_generation",
            status="success",
            message="HTML and Markdown reports generated successfully.",
            data=report_paths,
        ))

        logger.info("report_generation_done", paths=report_paths)
        return {
            **state,
            "report_paths": report_paths,
            "agent_logs": logs,
            "error": None,
        }

    except Exception as exc:
        logger.error("report_generation_failed", error=str(exc))
        logs.append(AgentLog(agent="report_generation", status="failed", message=str(exc), data=None))
        return {**state, "agent_logs": logs, "error": str(exc), "failed_agent": "report_generation"}
