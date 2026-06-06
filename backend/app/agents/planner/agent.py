"""Planner Agent — analyses dataset and determines problem type, target column, and pipeline."""

import json
from pathlib import Path

import pandas as pd
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from app.agents.state import AgentLog, PipelineState
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_SYSTEM_PROMPT = """You are an expert data scientist.
Analyse the provided dataset metadata and determine:
1. The ML problem type: classification, regression, time_series, or clustering.
2. The target column (if supervised).
3. Recommended pipeline steps.
4. Column categorizations (datetime, text, categorical, numerical).

Respond ONLY with valid JSON matching this schema:
{
  "problem_type": "classification|regression|time_series|clustering",
  "target_column": "column_name_or_null",
  "reasoning": "brief explanation",
  "recommended_pipeline": ["step1", "step2"],
  "datetime_columns": [],
  "text_columns": [],
  "categorical_columns": [],
  "numerical_columns": []
}"""


def _build_dataset_description(df: pd.DataFrame, target_column: str | None) -> str:
    shape = df.shape
    dtypes = df.dtypes.astype(str).to_dict()
    missing = df.isnull().sum().to_dict()
    sample_values = {col: df[col].dropna().head(3).tolist() for col in df.columns}
    cardinality = {col: int(df[col].nunique()) for col in df.columns}

    return json.dumps({
        "shape": {"rows": shape[0], "columns": shape[1]},
        "columns": list(df.columns),
        "dtypes": dtypes,
        "missing_values": missing,
        "cardinality": cardinality,
        "sample_values": sample_values,
        "provided_target_column": target_column,
    }, default=str)


def run_planner(state: PipelineState) -> PipelineState:
    logger.info("planner_agent_start", experiment_id=state["experiment_id"])
    logs: list[AgentLog] = list(state.get("agent_logs", []))

    try:
        df = pd.read_csv(state["dataset_path"], nrows=200)
        description = _build_dataset_description(df, state.get("target_column"))

        llm = ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL,
            google_api_key=settings.GOOGLE_API_KEY,
            temperature=0,
        )

        messages = [
            SystemMessage(content=_SYSTEM_PROMPT),
            HumanMessage(content=f"Dataset metadata:\n{description}"),
        ]

        response = llm.invoke(messages)
        raw = response.content.strip()

        # Strip markdown code fences if present
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]

        plan = json.loads(raw)

        logs.append(AgentLog(
            agent="planner",
            status="success",
            message=f"Detected problem type: {plan['problem_type']}. Target: {plan.get('target_column')}",
            data=plan,
        ))
        logger.info("planner_agent_done", problem_type=plan["problem_type"])

        return {
            **state,
            "problem_type": plan["problem_type"],
            "target_column": plan.get("target_column") or state.get("target_column"),
            "recommended_pipeline": plan.get("recommended_pipeline", []),
            "datetime_columns": plan.get("datetime_columns", []),
            "text_columns": plan.get("text_columns", []),
            "categorical_columns": plan.get("categorical_columns", []),
            "numerical_columns": plan.get("numerical_columns", []),
            "agent_logs": logs,
            "error": None,
        }

    except Exception as exc:
        logger.error("planner_agent_failed", error=str(exc))
        logs.append(AgentLog(agent="planner", status="failed", message=str(exc), data=None))
        return {**state, "agent_logs": logs, "error": str(exc), "failed_agent": "planner"}
