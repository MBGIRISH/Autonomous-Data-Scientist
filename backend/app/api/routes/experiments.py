"""Experiment routes — create, trigger pipeline, poll status, get results."""

import asyncio
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, WebSocket, WebSocketDisconnect, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user
from app.db.session import get_db, AsyncSessionLocal
from app.models.dataset import Dataset
from app.models.experiment import Experiment, ExperimentStatus
from app.models.project import Project
from app.models.user import User
from app.schemas.experiment import ExperimentCreate, ExperimentResponse
from app.core.logging import get_logger

router = APIRouter(prefix="/projects/{project_id}/experiments", tags=["experiments"])
logger = get_logger(__name__)

# Keys from PipelineState that are safe to serialise as JSONB
_SAFE_STATE_KEYS = {
    "problem_type", "target_column", "selected_models",
    "cleaning_report", "eda_summary", "chart_paths", "feature_names",
    "best_model_id", "best_model_metrics", "evaluation_results",
    "feature_importance", "lime_examples", "report_paths",
    "error", "failed_agent",
}


def _safe_pipeline_state(state: dict) -> dict:
    """Strip non-serialisable objects from pipeline state before persisting."""
    result = {}
    for k, v in state.items():
        if k not in _SAFE_STATE_KEYS:
            continue
        try:
            import json
            json.dumps(v)
            result[k] = v
        except (TypeError, ValueError):
            result[k] = str(v)
    return result


@router.post("", response_model=ExperimentResponse, status_code=status.HTTP_201_CREATED)
async def create_experiment(
    project_id: uuid.UUID,
    body: ExperimentCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> Experiment:
    proj = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == current_user.id)
    )
    if not proj.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    dataset_result = await db.execute(
        select(Dataset).where(Dataset.id == body.dataset_id, Dataset.project_id == project_id)
    )
    dataset_obj = dataset_result.scalar_one_or_none()
    if not dataset_obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found")

    experiment = Experiment(
        project_id=project_id,
        name=body.name,
        description=body.description,
        target_column=body.target_column,
        problem_type=body.problem_type,
        config=body.config or {},
        agent_logs=[],
        status=ExperimentStatus.pending.value,
    )
    db.add(experiment)
    await db.flush()
    await db.refresh(experiment)

    background_tasks.add_task(
        _run_pipeline_background,
        str(experiment.id),
        str(project_id),
        dataset_obj.file_path,
        body.target_column,
    )

    return experiment


@router.get("", response_model=list[ExperimentResponse])
async def list_experiments(
    project_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> list[Experiment]:
    result = await db.execute(
        select(Experiment)
        .where(Experiment.project_id == project_id)
        .order_by(Experiment.created_at.desc())
    )
    return list(result.scalars().all())


@router.get("/{experiment_id}", response_model=ExperimentResponse)
async def get_experiment(
    project_id: uuid.UUID,
    experiment_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> Experiment:
    result = await db.execute(
        select(Experiment).where(
            Experiment.id == experiment_id, Experiment.project_id == project_id
        )
    )
    exp = result.scalar_one_or_none()
    if not exp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Experiment not found")
    return exp


@router.websocket("/{experiment_id}/ws")
async def experiment_logs_ws(
    project_id: uuid.UUID,
    experiment_id: uuid.UUID,
    websocket: WebSocket,
) -> None:
    await websocket.accept()
    try:
        last_log_count = 0
        while True:
            async with AsyncSessionLocal() as db:
                result = await db.execute(
                    select(Experiment).where(Experiment.id == experiment_id)
                )
                exp = result.scalar_one_or_none()

            if not exp:
                await websocket.send_json({"error": "Experiment not found"})
                break

            logs = exp.agent_logs or []
            if len(logs) > last_log_count:
                for log in logs[last_log_count:]:
                    await websocket.send_json({"type": "log", "data": log})
                last_log_count = len(logs)

            if exp.status in (ExperimentStatus.completed.value, ExperimentStatus.failed.value):
                await websocket.send_json({"type": "terminal", "status": exp.status})
                break

            await asyncio.sleep(2)
    except WebSocketDisconnect:
        pass


async def _run_pipeline_background(
    experiment_id: str,
    project_id: str,
    dataset_path: str,
    target_column: str,
) -> None:
    from app.agents.workflow import get_pipeline
    from app.agents.state import PipelineState

    logger.info("pipeline_start", experiment_id=experiment_id)

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Experiment).where(Experiment.id == uuid.UUID(experiment_id))
        )
        exp = result.scalar_one_or_none()
        if exp:
            exp.status = ExperimentStatus.planning.value
            await db.commit()

    initial_state: PipelineState = {
        "experiment_id": experiment_id,
        "project_id": project_id,
        "dataset_path": dataset_path,
        "target_column": target_column,
        "problem_type": None,
        "recommended_pipeline": None,
        "feature_columns": None,
        "datetime_columns": [],
        "text_columns": [],
        "categorical_columns": [],
        "numerical_columns": [],
        "cleaned_dataset_path": None,
        "cleaning_report": None,
        "eda_summary": None,
        "chart_paths": [],
        "correlation_matrix": None,
        "engineered_dataset_path": None,
        "feature_names": None,
        "preprocessing_pipeline_path": None,
        "selected_models": None,
        "trained_models": None,
        "tuned_models": None,
        "evaluation_results": None,
        "best_model_id": None,
        "best_model_metrics": None,
        "shap_summary_path": None,
        "feature_importance": None,
        "lime_examples": None,
        "report_paths": None,
        "agent_logs": [],
        "error": None,
        "failed_agent": None,
    }

    try:
        pipeline = get_pipeline()
        final_state = await asyncio.to_thread(pipeline.invoke, initial_state)

        final_status = (
            ExperimentStatus.failed.value
            if final_state.get("error")
            else ExperimentStatus.completed.value
        )

        safe_state = _safe_pipeline_state(final_state)

        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(Experiment).where(Experiment.id == uuid.UUID(experiment_id))
            )
            exp = result.scalar_one_or_none()
            if exp:
                exp.status = final_status
                exp.agent_logs = final_state.get("agent_logs", [])
                exp.problem_type = final_state.get("problem_type")
                exp.target_column = final_state.get("target_column")
                exp.pipeline_state = safe_state
                await db.commit()

        logger.info("pipeline_complete", experiment_id=experiment_id, status=final_status)

    except Exception as exc:
        logger.error("pipeline_exception", experiment_id=experiment_id, error=str(exc))
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(Experiment).where(Experiment.id == uuid.UUID(experiment_id))
            )
            exp = result.scalar_one_or_none()
            if exp:
                exp.status = ExperimentStatus.failed.value
                existing_logs = exp.agent_logs or []
                exp.agent_logs = existing_logs + [
                    {
                        "agent": "system",
                        "status": "failed",
                        "message": str(exc),
                        "data": None,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    }
                ]
                await db.commit()
