"""Dataset upload and retrieval routes."""

import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user
from app.core.config import settings
from app.db.session import get_db
from app.models.dataset import Dataset
from app.models.project import Project
from app.models.user import User
from app.schemas.dataset import DatasetResponse, DatasetUploadResponse

router = APIRouter(prefix="/projects/{project_id}/datasets", tags=["datasets"])

_ALLOWED_MIMES = {"text/csv", "application/csv", "application/vnd.ms-excel",
                  "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                  "application/octet-stream", "application/json"}


@router.post("", response_model=DatasetUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_dataset(
    project_id: uuid.UUID,
    file: UploadFile = File(...),
    name: str = Form(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> DatasetUploadResponse:
    # Verify project ownership
    proj_result = await db.execute(select(Project).where(Project.id == project_id, Project.owner_id == current_user.id))
    if not proj_result.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    # Validate extension
    ext = Path(file.filename or "").suffix.lower()
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                            detail=f"Unsupported file type '{ext}'. Allowed: {settings.ALLOWED_EXTENSIONS}")

    # Validate file size
    content = await file.read()
    size_mb = len(content) / (1024 * 1024)
    if size_mb > settings.MAX_UPLOAD_SIZE_MB:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                            detail=f"File too large ({size_mb:.1f}MB). Max: {settings.MAX_UPLOAD_SIZE_MB}MB")

    # Save to disk
    upload_dir = Path(settings.UPLOAD_DIR) / str(project_id)
    upload_dir.mkdir(parents=True, exist_ok=True)
    dataset_id = uuid.uuid4()
    file_path = upload_dir / f"{dataset_id}{ext}"
    with open(file_path, "wb") as f:
        f.write(content)

    dataset = Dataset(
        id=dataset_id,
        project_id=project_id,
        name=name or Path(file.filename or "dataset").stem,
        original_filename=file.filename or "upload",
        file_path=str(file_path),
        file_size_bytes=len(content),
        file_format=ext.lstrip("."),
    )
    db.add(dataset)
    await db.flush()

    return DatasetUploadResponse(
        dataset_id=dataset_id,
        filename=file.filename or "",
        status="uploaded",
        message="Dataset uploaded successfully. Ready to run pipeline.",
    )


@router.get("", response_model=list[DatasetResponse])
async def list_datasets(
    project_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> list[Dataset]:
    proj = await db.execute(select(Project).where(Project.id == project_id, Project.owner_id == current_user.id))
    if not proj.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    result = await db.execute(select(Dataset).where(Dataset.project_id == project_id).order_by(Dataset.created_at.desc()))
    return list(result.scalars().all())


@router.get("/{dataset_id}", response_model=DatasetResponse)
async def get_dataset(
    project_id: uuid.UUID,
    dataset_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> Dataset:
    result = await db.execute(select(Dataset).where(Dataset.id == dataset_id, Dataset.project_id == project_id))
    dataset = result.scalar_one_or_none()
    if not dataset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found")
    return dataset
