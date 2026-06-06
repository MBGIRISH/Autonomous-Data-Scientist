"""ML Model routes — list, compare, download."""

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user
from app.db.session import get_db
from app.models.experiment import Experiment
from app.models.ml_model import MLModel
from app.models.project import Project
from app.models.user import User
from app.schemas.ml_model import MLModelResponse, ModelComparisonResponse

router = APIRouter(prefix="/projects/{project_id}/models", tags=["models"])


@router.get("", response_model=list[MLModelResponse])
async def list_models(
    project_id: uuid.UUID,
    experiment_id: uuid.UUID | None = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> list[MLModel]:
    proj = await db.execute(select(Project).where(Project.id == project_id, Project.owner_id == current_user.id))
    if not proj.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    query = select(MLModel).join(Experiment).where(Experiment.project_id == project_id)
    if experiment_id:
        query = query.where(MLModel.experiment_id == experiment_id)
    result = await db.execute(query.order_by(MLModel.created_at.desc()))
    return list(result.scalars().all())


@router.get("/{model_id}", response_model=MLModelResponse)
async def get_model(
    project_id: uuid.UUID,
    model_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> MLModel:
    result = await db.execute(
        select(MLModel).join(Experiment).where(MLModel.id == model_id, Experiment.project_id == project_id)
    )
    model = result.scalar_one_or_none()
    if not model:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Model not found")
    return model


@router.get("/{experiment_id}/compare", response_model=ModelComparisonResponse)
async def compare_models(
    project_id: uuid.UUID,
    experiment_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> ModelComparisonResponse:
    exp_result = await db.execute(select(Experiment).where(Experiment.id == experiment_id, Experiment.project_id == project_id))
    exp = exp_result.scalar_one_or_none()
    if not exp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Experiment not found")

    result = await db.execute(select(MLModel).where(MLModel.experiment_id == experiment_id))
    models = list(result.scalars().all())

    comparison_table = []
    for m in models:
        row = {"model": m.name, "algorithm": m.algorithm}
        if m.test_metrics:
            row.update(m.test_metrics)
        comparison_table.append(row)

    primary = "accuracy" if exp.problem_type == "classification" else "r2"
    return ModelComparisonResponse(
        models=models,
        best_model_id=exp.best_model_id,
        comparison_table=comparison_table,
        metric_name=primary,
    )
